import time
import os
import sys

# Force console output to UTF-8
os.environ["PYTHONUTF8"] = "1"
sys.stdout.reconfigure(encoding='utf-8')

print("--- Starting Delay Analysis ---")

start = time.time()
print("\n[1] Importing modules...")
from intelligence_module.chatbot import ask_question
from voice_cloning.text_utils import chunk_text
from voice_cloning.tts_engine import generate_voice
from app import AUDIO_FOLDER
print(f"    Done in {time.time() - start:.2f}s")

# 1. Measure LLM Generation
start = time.time()
print("\n[2] Asking Gemini a question (generating transcript)...")
topic = "Artificial Intelligence"
question = "What is a neural network?"
answer = ask_question(question, tutor="luna", topic=topic)
llm_time = time.time() - start
print(f"    Done in {llm_time:.2f}s")
print(f"    Transcript: {answer}\n")

# 2. Measure Chunking
start = time.time()
print("[3] Performing punctuation/clause chunking...")
chunks = [c.strip() for c in chunk_text(answer, max_sentences=1) if c.strip()]
chunk_time = time.time() - start
print(f"    Done in {chunk_time:.2f}s. Resulted in {len(chunks)} chunks.")
for i, c in enumerate(chunks):
    print(f"    - Chunk {i+1}: '{c}' ({len(c)} chars, {len(c.split())} words)")

# 3. Measure Coqui TTS on CPU
print("\n[4] Generating Audio for First Chunk with Coqui TTS...")
first_chunk = chunks[0] if chunks else "Hello."
filename = os.path.join(AUDIO_FOLDER, "test_measurement.wav")
start = time.time()
generate_voice(text=first_chunk, avatar="luna", output_path=filename)
tts_time = time.time() - start
print(f"    TTS First Chunk Done in {tts_time:.2f}s")

print(f"\n--- Analysis Summary ---")
print(f"Wait before Transcript Appears: {llm_time:.2f} seconds")
print(f"Wait before FIRST Audio Plays:  {llm_time + tts_time:.2f} seconds")
print(f"TTS computation speed: approx {tts_time / max(len(first_chunk.split()), 1):.2f} seconds per word.")
