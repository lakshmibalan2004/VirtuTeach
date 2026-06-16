import os
import sys
import uuid
import traceback
import threading
import time
import io

# Fix UnicodeEncodeError on Windows (emoji in print statements)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from flask import Flask, send_from_directory, request
from flask_socketio import SocketIO, emit

# ── Ensure intelligence_module can resolve its own siblings
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "intelligence_module"))

from intelligence_module.chatbot import ask_question
from voice_cloning.tts_engine import generate_voice
from intelligence_module.ingest import ingest_single_pdf
import intelligence_module.chatbot as chatbot
from voice_cloning.text_utils import chunk_text

app = Flask(__name__, static_folder="static")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# Ensure audio output folder exists
AUDIO_FOLDER = os.path.join("static", "audio")
os.makedirs(AUDIO_FOLDER, exist_ok=True)


# ── Serve index.html at root
@app.route("/")
def serve_index():
    return send_from_directory(".", "index.html")


# ── Serve any other HTML / JS / CSS / asset files from project root
@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(".", filename)


# ── Upload PDF Route
@app.route("/upload_pdf", methods=["POST"])
def upload_pdf():
    if "pdf" not in request.files:
        return {"error": "No file part"}, 400
    file = request.files["pdf"]
    if file.filename == "":
        return {"error": "No selected file"}, 400
    if file and file.filename.endswith(".pdf"):
        data_dir = os.path.join(os.path.dirname(__file__), "intelligence_module", "data")
        os.makedirs(data_dir, exist_ok=True)
        pdf_path = os.path.join(data_dir, file.filename)
        file.save(pdf_path)
        try:
            ingest_single_pdf(pdf_path)
            chatbot.reload_vectorstore()
            return {"status": "success"}, 200
        except Exception as e:
            traceback.print_exc()
            return {"error": str(e)}, 500
    return {"error": "Invalid file type"}, 400


# ── Progress pinger: emits a "still working" status every 6s during slow TTS
def _ping_progress(sid, stop_event):
    steps = [
        "Asking AI tutor…",
        "Synthesizing voice — this takes 30–90s on CPU, please wait…",
        "Still generating voice, almost there…",
        "Voice synthesis in progress…",
        "Nearly done, hang tight…",
    ]
    idx = 0
    while not stop_event.is_set():
        time.sleep(6)
        if not stop_event.is_set():
            msg = steps[min(idx, len(steps) - 1)]
            socketio.emit("lesson_status", {"status": "generating", "message": msg}, to=sid)
            idx += 1


# =========================================
# CHUNKED TTS HELPER  (with cancellation + TTS lock)
# =========================================

# Only one Coqui TTS call at a time (model is not thread-safe)
_tts_lock = threading.Lock()

# Cancels the active lesson/doubt chunk stream
_current_cancel = threading.Event()

# Cancels the background greeting pre-build
_prebuild_cancel = threading.Event()


def _emit_chunks(text, tutor, sid, event_name, cancel_evt=None):
    """
    Split text into 2-sentence chunks, generate each with Coqui TTS, and
    emit immediately so the client can start playback within ~10s.

    BUG FIX: filter empty chunks BEFORE computing total so is_last is
    always emitted correctly — previously a trailing blank chunk meant
    is_last:true was never sent and the audio queue never finished.
    """
    # Filter empties first so total and is_last are always accurate.
    # Edge TTS is fast, so we send the entire text as a single chunk for perfect continuity.
    chunks = [text.strip()] if text.strip() else []
    total  = len(chunks)
    if total == 0:
        return
    print(f"[TTS] {total} chunks for '{event_name}'")

    for i, chunk in enumerate(chunks):
        # Check cancellation BEFORE acquiring the lock
        if cancel_evt and cancel_evt.is_set():
            print(f"[TTS] Cancelled at chunk {i+1}/{total}")
            return

        try:
            filename    = f"{uuid.uuid4()}.wav"
            output_path = os.path.join(AUDIO_FOLDER, filename)

            with _tts_lock:
                # Re-check after acquiring lock — a doubt may have arrived
                if cancel_evt and cancel_evt.is_set():
                    print(f"[TTS] Cancelled (acquired lock) at chunk {i+1}/{total}")
                    return
                actual_path = generate_voice(text=chunk, avatar=tutor.lower(),
                                             output_path=output_path)

            audio_file = os.path.basename(actual_path)
            print(f"[TTS] Chunk {i+1}/{total} ready -> {audio_file}")
            socketio.emit(event_name, {
                "audio":   "/static/audio/" + audio_file,
                "text":    chunk,
                "tutor":   tutor,
                "chunk":   i,
                "total":   total,
                "is_last": (i == total - 1),
            }, to=sid)

        except Exception as e:
            print(f"[TTS] Chunk {i+1} error: {e}")
            traceback.print_exc()


# =========================================
# START LESSON  (RAG -> chunked TTS)
# =========================================
@socketio.on("request_lesson")
def handle_lesson(data):
    global _current_cancel

    topic  = data.get("topic", "Artificial Intelligence")
    tutor  = data.get("tutor", "Luna")
    is_pdf = data.get("isCustomPdf", False)
    sid    = request.sid

    # Cancel greeting prebuild + any ongoing chunk stream so TTS is free
    _prebuild_cancel.set()
    _current_cancel.set()
    cancel = threading.Event()
    _current_cancel = cancel

    print(f"[Lesson] Requested: {topic} | Tutor: {tutor}")
    emit("lesson_status", {"status": "generating", "message": "Generating lesson..."})

    def _run():
        try:
            lesson_text = ask_question(topic, tutor=tutor, topic=topic, is_pdf=is_pdf)
            print(f"[Lesson] {len(lesson_text)} chars — starting chunked TTS...")
            _emit_chunks(lesson_text, tutor, sid, "tutor_response", cancel_evt=cancel)
            if not cancel.is_set():
                socketio.emit("lesson_status", {"status": "done", "message": "Done"}, to=sid)
        except Exception as e:
            print(f"[Lesson] Error: {e}")
            traceback.print_exc()
            socketio.emit("lesson_error", {"message": str(e)}, to=sid)

    threading.Thread(target=_run, daemon=True).start()


# =========================================
# DOUBT / CHATBOT  (question -> chunked TTS)
# =========================================
@socketio.on("ask_doubt")
def handle_doubt(data):
    global _current_cancel

    question = data.get("question", "")
    tutor    = data.get("tutor", "Luna")
    topic    = data.get("topic", "")
    is_pdf   = data.get("isCustomPdf", False)
    sid      = request.sid

    # Cancel greeting prebuild + any ongoing chunk stream so TTS is free
    _prebuild_cancel.set()
    _current_cancel.set()
    cancel = threading.Event()
    _current_cancel = cancel

    print(f"[Doubt] {question[:60]} | Tutor: {tutor}")
    emit("lesson_status", {"status": "generating", "message": "Thinking..."})

    def _run():
        try:
            answer_text = ask_question(question, tutor=tutor, topic=topic, is_pdf=is_pdf)
            print(f"[Doubt] {len(answer_text)} chars — starting chunked TTS...")
            _emit_chunks(answer_text, tutor, sid, "doubt_audio", cancel_evt=cancel)
            if not cancel.is_set():
                socketio.emit("lesson_status", {"status": "done", "message": "Done"}, to=sid)
        except Exception as e:
            print(f"[Doubt] Error: {e}")
            traceback.print_exc()
            socketio.emit("lesson_error", {"message": str(e)}, to=sid)

    threading.Thread(target=_run, daemon=True).start()



# =========================================
# GREETING  (pre-generated at startup for instant delivery)
# =========================================
_GREETINGS = {
    "luna": [
        "Hey there! I'm Luna, your friendly AI tutor. Click 'Start Lesson' whenever you're ready and I'll walk you through everything step by step!",
        "Hi! Luna here — excited to learn with you today. Hit 'Start Lesson' to kick things off!",
        "Hello! I'm Luna. Ready to dive in? Just click 'Start Lesson' and let's explore together!",
    ],
    "leo": [
        "Hello! I'm Leo, your AI tutor. When you're ready, click 'Start Lesson' and we'll get straight to the point.",
        "Hey! Leo here. Let's make this session efficient and insightful — click 'Start Lesson' to begin.",
        "Good to see you! I'm Leo. Click 'Start Lesson' and I'll break the topic down clearly for you.",
    ],
}

# Cache: tutor_key -> (audio_filename, text)
# Fixed filenames so cached WAVs survive server restarts.
_GREETING_CACHE = {}

def _prebuild_greetings():
    """
    Pre-generate one greeting WAV per tutor at startup.
    Uses _tts_lock so it doesn't race with lesson TTS.
    Checks _prebuild_cancel so a lesson/doubt request stops it immediately.
    First run: ~60-90s per missing tutor. Subsequent restarts: instant cache hit.
    """
    for key, lines in _GREETINGS.items():
        if _prebuild_cancel.is_set():
            print(f"[Greeting] Prebuild cancelled before '{key}'")
            return
        text     = lines[0]
        filename = f"greet_cached_{key}.wav"
        fpath    = os.path.join(AUDIO_FOLDER, filename)
        if os.path.exists(fpath):
            print(f"[Greeting] Cache HIT for '{key}' -> {filename}")
            _GREETING_CACHE[key] = (filename, text)
            continue
        try:
            print(f"[Greeting] Pre-generating for '{key}' (first run only)...")
            with _tts_lock:
                # Give up immediately if a lesson/doubt arrived while waiting
                if _prebuild_cancel.is_set():
                    print(f"[Greeting] Prebuild cancelled (lock acquired) for '{key}'")
                    return
                actual = generate_voice(text=text, avatar=key, output_path=fpath)
            _GREETING_CACHE[key] = (os.path.basename(actual), text)
            print(f"[Greeting] Cache READY for '{key}'")
        except Exception as e:
            print(f"[Greeting] Pre-build failed for '{key}': {e}")
            traceback.print_exc()

# Kick off pre-build in background — will pause the moment a lesson starts
threading.Thread(target=_prebuild_greetings, daemon=True).start()


@socketio.on("request_greeting")
def handle_greeting(data):
    tutor = data.get("tutor", "Luna")
    sid   = request.sid
    key   = tutor.lower()

    print(f"[Greeting] Request from {tutor} (sid={sid[:8]}...)")

    # Fast path: cached WAV already on disk -> emit instantly, zero TTS wait
    if key in _GREETING_CACHE:
        audio_file, text = _GREETING_CACHE[key]
        print(f"[Greeting] Serving from cache -> {audio_file}")
        socketio.emit("greeting_audio", {
            "audio": "/static/audio/" + audio_file,
            "text":  text,
            "tutor": tutor,
        }, to=sid)
        return

    # Slow path: cache still building (first-ever startup only)
    # Generate on-demand in a thread; next time will be a cache hit.
    text = _GREETINGS.get(key, _GREETINGS["luna"])[0]

    def _do_greeting():
        try:
            filename    = f"greet_{uuid.uuid4()}.wav"
            output_path = os.path.join(AUDIO_FOLDER, filename)
            actual_path = generate_voice(text=text, avatar=key, output_path=output_path)
            audio_file  = os.path.basename(actual_path)
            print(f"[Greeting] Generated (slow path) -> {audio_file}")
            socketio.emit("greeting_audio", {
                "audio": "/static/audio/" + audio_file,
                "text":  text,
                "tutor": tutor,
            }, to=sid)
        except Exception as e:
            print(f"[Greeting] Error: {e}")
            traceback.print_exc()

    threading.Thread(target=_do_greeting, daemon=True).start()



if __name__ == "__main__":
    print("🚀 VirtuTeach se rver running at http://localhost:5000")
    socketio.run(app, port=5000, debug=False)