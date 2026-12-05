"""Kibo ears: record from the microphone and transcribe locally.

Press ENTER to start recording, ENTER again to stop. The audio is turned into
text on this computer with faster-whisper (no internet needed after the first
model download).

Usage (from the project root):
    .venv\\Scripts\\python.exe voice/listen.py
"""

import queue
import sys
import time

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000  # Whisper expects 16 kHz mono audio.
MODEL_SIZE = "small"
# Hints so Whisper spells the robot name correctly (not "Keepo" or "people").
INITIAL_PROMPT = "Hello Kibo. Kibo is a friendly home robot."
HOTWORDS = "Kibo"
LANGUAGE = "en"


def check_microphone():
    """Exit with a clear message if there is no input device."""
    try:
        sd.check_input_settings(samplerate=SAMPLE_RATE, channels=1)
        device = sd.query_devices(kind="input")
    except (sd.PortAudioError, ValueError) as error:
        print(f"ERROR: no microphone found or it cannot be used ({error}).")
        print("Check that a mic is plugged in, enabled in Windows Sound settings,")
        print("and allowed in Settings > Privacy > Microphone.")
        sys.exit(1)
    print(f"Microphone: {device['name']}")


def record_until_enter():
    """Record mono audio until the user presses ENTER. Returns a float32 array."""
    chunks = queue.Queue()

    def on_audio(indata, frames, time_info, status):
        # Runs in a separate audio thread: just copy the data into the queue.
        chunks.put(indata.copy())

    input("Press ENTER to start recording...")
    with sd.InputStream(
        samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=on_audio
    ):
        input("Recording... press ENTER to stop.")

    pieces = []
    while not chunks.empty():
        pieces.append(chunks.get())
    if not pieces:
        return np.zeros(0, dtype="float32")
    return np.concatenate(pieces).flatten()


def load_model():
    """Load Whisper on the CPU. The first run downloads the model (~500 MB)."""
    print(f"Loading Whisper '{MODEL_SIZE}' model (first run downloads it)...")
    # Later, to use the GPU (RTX 4050) once CUDA libraries are installed:
    #   WhisperModel(MODEL_SIZE, device="cuda", compute_type="float16")
    return WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")


def transcribe(model, audio):
    """Return (text, seconds taken)."""
    start = time.perf_counter()
    # vad_filter drops silent parts, so Whisper does not invent words from silence.
    segments, _info = model.transcribe(
        audio,
        language=LANGUAGE,
        vad_filter=True,
        initial_prompt=INITIAL_PROMPT,
        hotwords=HOTWORDS,
    )
    # `segments` is lazy: the real work happens while we loop over it.
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text, time.perf_counter() - start


def main():
    check_microphone()
    model = load_model()

    audio = record_until_enter()
    duration = len(audio) / SAMPLE_RATE
    if duration < 0.3:
        print("Recording was too short, nothing to transcribe.")
        return
    print(f"Recorded {duration:.1f} seconds. Transcribing...")

    text, seconds = transcribe(model, audio)
    print(f"\nText: {text if text else '(no speech detected)'}")
    print(f"Transcription took {seconds:.2f} seconds.")


if __name__ == "__main__":
    main()
