"""Kibo voice: turn English text into speech locally with Piper TTS.

The text comes from the command line. The audio is generated on this computer
(no internet needed after the voice file is downloaded) and played through the
speakers.

Usage (from the project root):
    .venv\\Scripts\\python.exe voice/speak.py
    .venv\\Scripts\\python.exe voice/speak.py "I can solve math problems!"

Download the voice once (into the models/ folder):
    .venv\\Scripts\\python.exe -m piper.download_voices en_US-amy-medium --download-dir models
"""

import sys
import time
from pathlib import Path

import numpy as np
import sounddevice as sd
from piper_tts import PiperVoice

DEFAULT_TEXT = "Hello! I am Kibo, your robot friend."
VOICE_NAME = "en_US-amy-medium"
VOICE_PATH = Path(__file__).parent.parent / "models" / f"{VOICE_NAME}.onnx"


def load_voice():
    """Load the Piper voice, or exit with a clear message if it is missing."""
    if not VOICE_PATH.exists():
        print(f"ERROR: voice file not found: {VOICE_PATH}")
        print("Download it with:")
        print(
            f"  .venv\\Scripts\\python.exe -m piper.download_voices {VOICE_NAME} "
            "--download-dir models"
        )
        sys.exit(1)
    return PiperVoice.load(VOICE_PATH)


def generate(voice, text):
    """Return (audio as int16 numpy array, sample rate, seconds taken)."""
    start = time.perf_counter()
    chunks = list(voice.synthesize(text))  # one chunk per sentence
    seconds = time.perf_counter() - start
    audio = np.concatenate([chunk.audio_int16_array for chunk in chunks])
    return audio, chunks[0].sample_rate, seconds


def play(audio, sample_rate):
    """Play the audio through the default speakers and wait until it ends."""
    try:
        sd.play(audio, sample_rate)
        sd.wait()
    except sd.PortAudioError as error:
        print(f"ERROR: cannot play audio ({error}). Check your speakers.")
        sys.exit(1)


def main():
    text = " ".join(sys.argv[1:]).strip() or DEFAULT_TEXT
    voice = load_voice()

    audio, sample_rate, seconds = generate(voice, text)
    length = len(audio) / sample_rate
    print(f"Text: {text}")
    print(f"Generated {length:.1f} seconds of audio in {seconds:.2f} seconds.")

    play(audio, sample_rate)


if __name__ == "__main__":
    main()
