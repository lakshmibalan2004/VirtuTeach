import os
import asyncio
import edge_tts
import time

# Edge-TTS voices
# Luna -> Friendly and bright tone
# Leo -> Mature, deeper tone
VOICE_MAPPING = {
    "luna": "en-US-JennyNeural",
    "leo": "en-US-ChristopherNeural"
}

def generate_voice(text: str, avatar: str, output_path: str) -> str:
    """
    Generate speech using Microsoft Edge TTS (cloud).
    This runs nearly instantaneously and uses zero CPU/VRAM.

    Parameters
    ----------
    text        : Text to speak.
    avatar      : 'luna' or 'leo' — maps to an Edge voice.
    output_path : Path to write the output file.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    avatar_key = avatar.lower()
    voice = VOICE_MAPPING.get(avatar_key, "en-US-JennyNeural")

    print(f"[TTS] Generating with Edge-TTS voice '{voice}' ({len(text)} chars)...")

    start_time = time.time()

    async def _run_tts():
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)

    try:
        # Run async save synchronously because app.py calls it from a thread
        asyncio.run(_run_tts())
    except Exception as e:
        print(f"[TTS] Edge-TTS API Error: {e}")

    elapsed = time.time() - start_time
    print(f"[TTS] DONE in {elapsed:.2f} seconds → {output_path}")

    return output_path