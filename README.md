# Rafiq

Rafiq is a cute home companion robot. It sees with a camera, listens, talks, and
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
