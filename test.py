import os
from voice_cloning.tts_engine import generate_voice

def main():
    print("Testing Coqui TTS Generation...")
    output = generate_voice(
        text="Hello, this is a test of Coqui TTS.",
        avatar="luna",
        output_path="test_coqui.wav"
    )
    print(f"Test complete. Audio saved to: {output}")

if __name__ == "__main__":
    main()
