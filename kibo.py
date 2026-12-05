"""Kibo's first real conversation: ears + brain + voice (+ eyes on request).

Loop: press ENTER to talk, ENTER again to stop. Kibo transcribes what you said
(voice/listen.py), asks Claude (Haiku for normal talk, Sonnet with a camera
photo when you say "look" or "what do you see"), then speaks the answer
(voice/speak.py). Say "goodbye" to quit.

Usage (from the project root):
    .venv\\Scripts\\python.exe kibo.py
"""

import base64
import re
import sys
import time
from pathlib import Path

import anthropic

from vision.ask_camera import (
    MODEL as VISION_MODEL,
    PRICE_INPUT_PER_MTOK as VISION_PRICE_IN,
    PRICE_OUTPUT_PER_MTOK as VISION_PRICE_OUT,
    capture_photo,
    estimate_cost,
    load_api_key,
)
from voice.listen import (
    SAMPLE_RATE,
    check_microphone,
    load_model,
    record_until_enter,
    transcribe,
)
from voice.speak import generate, load_voice, play

CHAT_MODEL = "claude-haiku-5-5"
# Haiku 5.5 price in USD per 1 million tokens (prompts up to 100K tokens).
CHAT_PRICE_IN = 0.10
CHAT_PRICE_OUT = 0.50

SYSTEM_PROMPT = (
    "You are Kibo, a friendly, curious robot companion living in a home. "
    "Your answers will be spoken out loud, so reply in short, clear spoken "
    "English: 1 to 3 sentences. Never use markdown, lists, symbols or emojis. "
    "Write numbers and math the way you would say them. "
    "Be warm and a little playful."
)

# Words that make Kibo look through the camera instead of just talking.
CAMERA_PATTERN = re.compile(r"\blook|what do you see", re.IGNORECASE)
GOODBYE_PATTERN = re.compile(r"\bgood\s?bye\b", re.IGNORECASE)

SHOW_CAMERA_PREVIEW = True  # small window while taking the photo, so you can aim

MAX_HISTORY_MESSAGES = 20  # keep the last 10 exchanges so cost stays small
MIN_RECORDING_SECONDS = 0.3


def wants_camera(text: str) -> bool:
    """True if the user asked Kibo to look at something."""
    return bool(CAMERA_PATTERN.search(text))


def build_user_content(text: str, image_path: Path | None):
    """Plain text, or an image block + text block when a photo is attached."""
    if image_path is None:
        return text
    image_b64 = base64.standard_b64encode(image_path.read_bytes()).decode("utf-8")
    return [
        {"type": "image", "source": {
            "type": "base64", "media_type": "image/jpeg", "data": image_b64}},
        {"type": "text", "text": text},
    ]


def ask_claude(client, history, text, image_path=None):
    """Ask Claude with the conversation so far.

    Uses Sonnet when a photo is attached, otherwise Haiku.
    Returns (answer, model, input_tokens, output_tokens, seconds).
    Raises anthropic errors; the caller handles them.
    """
    use_vision = image_path is not None
    model = VISION_MODEL if use_vision else CHAT_MODEL
    messages = history + [
        {"role": "user", "content": build_user_content(text, image_path)}
    ]

    start = time.perf_counter()
    response = client.messages.create(
        model=model,
        max_tokens=4000 if use_vision else 2000,  # thinking tokens count here too
        system=SYSTEM_PROMPT,
        # Normal chat: low effort = fast replies. Photos/math: medium.
        output_config={"effort": "medium" if use_vision else "low"},
        messages=messages,
    )
    seconds = time.perf_counter() - start

    if response.stop_reason == "refusal":
        answer = "Sorry, I can't help with that one."
    else:
        answer = "".join(b.text for b in response.content if b.type == "text").strip()
    if not answer:
        answer = "Hmm, I got stuck. Can you say that again?"

    usage = response.usage
    return answer, model, usage.input_tokens, usage.output_tokens, seconds


def remember(history, text, answer, with_photo):
    """Store the exchange. Photos are not stored (too costly to resend)."""
    note = f"{text} (I showed you a camera photo.)" if with_photo else text
    history.append({"role": "user", "content": note})
    history.append({"role": "assistant", "content": answer})
    while len(history) > MAX_HISTORY_MESSAGES:
        del history[:2]  # drop the oldest exchange, keep user/assistant pairs


def say(voice, text):
    """Print and speak text. Returns seconds spent (generating + playing)."""
    print(f"Kibo: {text}")
    start = time.perf_counter()
    audio, sample_rate, _gen_seconds = generate(voice, text)
    play(audio, sample_rate)
    return time.perf_counter() - start


def describe_api_error(error) -> str:
    if isinstance(error, anthropic.AuthenticationError):
        return "The API key is invalid. Check ANTHROPIC_API_KEY in .env."
    if isinstance(error, anthropic.RateLimitError):
        return "Rate limit reached. Wait a bit and try again."
    if isinstance(error, anthropic.APIConnectionError):
        return "No connection to the API. Check your internet."
    if isinstance(error, anthropic.APIStatusError):
        return f"API error ({error.status_code}): {error.message}"
    return str(error)


def conversation_turn(client, voice, whisper, history):
    """One round: listen -> think -> speak. Returns False when the user quits."""
    audio = record_until_enter()
    duration = len(audio) / SAMPLE_RATE
    if duration < MIN_RECORDING_SECONDS:
        print("That was too short, try again.")
        return True

    text, listen_seconds = transcribe(whisper, audio)
    if not text:
        print("I did not hear anything, try again.")
        return True
    print(f"You: {text}")

    if GOODBYE_PATTERN.search(text):
        say(voice, "Goodbye! It was fun talking with you.")
        return False

    image_path = None
    if wants_camera(text):
        print("(Looking through the camera...)")
        try:
            image_path = capture_photo(preview=SHOW_CAMERA_PREVIEW)
        except SystemExit as error:  # open_camera exits with a clear message
            print(error)
            say(voice, "Sorry, I cannot open my camera right now.")
            return True

    try:
        answer, model, tokens_in, tokens_out, think_seconds = ask_claude(
            client, history, text, image_path
        )
    except (anthropic.APIError, anthropic.APIConnectionError) as error:
        print(f"ERROR: {describe_api_error(error)}")
        say(voice, "Sorry, I had a problem thinking about that.")
        return True

    remember(history, text, answer, with_photo=image_path is not None)
    speak_seconds = say(voice, answer)

    if image_path is not None:
        price_in, price_out = VISION_PRICE_IN, VISION_PRICE_OUT
    else:
        price_in, price_out = CHAT_PRICE_IN, CHAT_PRICE_OUT
    cost = estimate_cost(tokens_in, tokens_out, price_in, price_out)
    print(
        f"[{model}] listen {listen_seconds:.1f}s | think {think_seconds:.1f}s | "
        f"speak {speak_seconds:.1f}s | tokens {tokens_in} in / {tokens_out} out | "
        f"cost ${cost:.5f}\n"
    )
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    client = anthropic.Anthropic(api_key=load_api_key())
    check_microphone()
    whisper = load_model()
    voice = load_voice()

    history = []
    print('\nKibo is ready. Say "goodbye" to quit, or press Ctrl+C.\n')
    try:
        while conversation_turn(client, voice, whisper, history):
            pass
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == "__main__":
    main()
