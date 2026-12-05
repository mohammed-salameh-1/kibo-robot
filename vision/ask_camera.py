"""Kibo eyes + brain test.

Live webcam preview. SPACE captures a photo and sends it to Claude with a
question. ESC quits.

Usage (from the project root, inside the venv):
    python vision/ask_camera.py
    python vision/ask_camera.py "What color is the object in my hand?"
"""

import argparse
import base64
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import anthropic
import cv2
from dotenv import load_dotenv

MODEL = "claude-sonnet-5-5"
# Sonnet 5.5 price in USD per 1 million tokens (checked 2026-12-04).
PRICE_INPUT_PER_MTOK = 2.00
PRICE_OUTPUT_PER_MTOK = 10.00

DEFAULT_QUESTION = (
    "Describe what you see. If there is a math problem, solve it step by step."
)
SYSTEM_PROMPT = (
    "You are Kibo, a friendly home robot helper. "
    "Always answer in clear, short, friendly English. "
    "Keep answers short and clear, in a playful, funny robot style with a little joke. "
    "For math, show only the essential steps."
)

CAPTURES_DIR = Path(__file__).parent / "captures"
WINDOW_NAME = "Kibo camera"
KEY_SPACE = 32
KEY_ESC = 27


def load_api_key() -> str:
    """Read ANTHROPIC_API_KEY from the .env file, or exit with a clear message."""
    # .env lives in the project root, one folder above vision/.
    load_dotenv(Path(__file__).parent.parent / ".env")
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        sys.exit(
            "ERROR: ANTHROPIC_API_KEY is missing.\n"
            "1) Copy .env.example to .env\n"
            "2) Put your key after ANTHROPIC_API_KEY=\n"
            "3) Run this script again."
        )
    return key


def open_camera(index: int = 0) -> cv2.VideoCapture:
    """Open the webcam, or exit with a clear message if it is not available."""
    # CAP_DSHOW is the DirectShow backend: faster and more reliable on Windows.
    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not camera.isOpened():
        sys.exit(
            "ERROR: Could not open the camera. Check that it is connected, "
            "not used by another app (Zoom, Teams...), and allowed in "
            "Windows Settings > Privacy > Camera."
        )
    return camera


def save_frame(frame) -> Path:
    """Save a frame as a JPEG named with the current timestamp."""
    CAPTURES_DIR.mkdir(exist_ok=True)
    path = CAPTURES_DIR / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.jpg"
    cv2.imwrite(str(path), frame)
    return path


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    price_input: float = PRICE_INPUT_PER_MTOK,
    price_output: float = PRICE_OUTPUT_PER_MTOK,
) -> float:
    """Estimated cost in USD for one request (prices are per 1M tokens)."""
    return (input_tokens * price_input + output_tokens * price_output) / 1_000_000


def capture_photo(camera_index: int = 0, warmup_frames: int = 10) -> Path:
    """Open the camera, take one photo, close the camera, return the saved path.

    The first frames of a webcam are often dark while auto-exposure settles,
    so we read a few frames and keep the last one.
    """
    camera = open_camera(camera_index)
    try:
        frame = None
        for _ in range(warmup_frames):
            ok, frame = camera.read()
            if not ok:
                sys.exit("ERROR: Camera opened but returned no image.")
        return save_frame(frame)
    finally:
        camera.release()


def ask_claude(client: anthropic.Anthropic, image_path: Path, question: str) -> None:
    """Send the photo and the question to Claude, then print answer and stats."""
    image_b64 = base64.standard_b64encode(image_path.read_bytes()).decode("utf-8")
    print("Asking Claude... (please wait)")

    start = time.perf_counter()
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4000,  # thinking tokens count here too, so keep room
            system=SYSTEM_PROMPT,
            output_config={"effort": "medium"},  # balance speed and quality
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": image_b64,
                    }},
                    {"type": "text", "text": question},
                ],
            }],
        )
    except anthropic.AuthenticationError:
        print("ERROR: The API key is invalid. Check ANTHROPIC_API_KEY in .env.")
        return
    except anthropic.RateLimitError:
        print("ERROR: Rate limit reached. Wait a bit and try again.")
        return
    except anthropic.APIConnectionError:
        print("ERROR: No connection to the API. Check your internet.")
        return
    except anthropic.APIStatusError as error:
        print(f"ERROR: API returned an error ({error.status_code}): {error.message}")
        return
    elapsed = time.perf_counter() - start

    if response.stop_reason == "refusal":
        print("Claude declined to answer this one.")
    # The reply is a list of blocks; we only print the text ones.
    answer = "".join(b.text for b in response.content if b.type == "text")

    usage = response.usage
    print("\n--- Answer ---")
    print(answer)
    print("\n--- Stats ---")
    print(f"Response time : {elapsed:.1f} s")
    print(f"Input tokens  : {usage.input_tokens}")
    print(f"Output tokens : {usage.output_tokens}")
    print(f"Estimated cost: ${estimate_cost(usage.input_tokens, usage.output_tokens):.4f}")
    print("--------------\n")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Ask Claude about what the camera sees.")
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION,
                        help="Question about the photo (optional)")
    args = parser.parse_args()

    client = anthropic.Anthropic(api_key=load_api_key())
    camera = open_camera()
    print("Camera is on. Press SPACE to capture and ask, ESC to quit.")
    print(f"Question: {args.question}")
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                sys.exit("ERROR: Camera opened but returned no image.")

            preview = frame.copy()
            cv2.putText(preview, "SPACE = capture | ESC = quit", (10, 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow(WINDOW_NAME, preview)

            key = cv2.waitKey(1) & 0xFF
            if key == KEY_ESC:
                break
            if key == KEY_SPACE:
                path = save_frame(frame)
                print(f"Saved: {path}")
                ask_claude(client, path, args.question)
            # Stop if the user closed the window with the X button.
            if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
