# Kibo

Kibo is a cute home companion robot. It sees with a camera, listens, talks, and
shows solutions on its face screen. It follows and helps the user hands-free
(cooking, studying). This is a mechatronics engineering project.

## Architecture

- **Brain:** Raspberry Pi 5 running Python
- **Body:** ESP32 running C++
- **AI:** Claude API (Haiku 5.5 for quick questions, Sonnet 5.5 for images and math)

## Status

Phase 1: everything runs on a laptop (Windows, Python 3.12) before buying hardware.

## Setup

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # then add your ANTHROPIC_API_KEY
```

## How this was built

I designed the robot, made the project decisions, tested everything, and understand
the code. I used Claude Code as an AI coding assistant to write and explain code.
`docs/devlog.md` records what I learned at each step.

## Run

Use the project's virtual environment Python, because the libraries are installed only there:

```
.venv\Scripts\python.exe vision\ask_camera.py
```

Press SPACE to capture a photo and ask Kibo, ESC to quit.

### Talk to Kibo (ears + brain + voice)

```
.venv\Scripts\python.exe kibo.py
```

Press ENTER to start talking, ENTER again to stop. Kibo listens (Whisper, local),
thinks (Claude Haiku 5.5), and answers out loud (Piper, local). Say "look" or
"what do you see" and Kibo takes a camera photo and uses Claude Sonnet 5.5 instead.
Say "goodbye" to quit. After each answer it prints the time of each part and the cost.

Test the parts alone: `voice/listen.py` (ears), `voice/speak.py "text"` (voice).
