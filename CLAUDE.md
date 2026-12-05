# Kibo - Project Guide

Kibo is a cute home companion robot that sees with a camera, listens, talks,
and shows solutions on its face screen.

- **Brain:** Raspberry Pi 5 (Python)
- **Body:** ESP32 (C++)
- **AI:** Claude API (Haiku 5.5 for quick questions, Sonnet 5.5 for images and math)
- **Current stage:** Phase 1 - everything runs on the developer's laptop
  (Windows, Python 3.12, RTX 4050) before buying parts.

## Rules (always follow)

- The user (Mohammed, mechatronics student) is a beginner programmer. Always talk to
  him in Arabic (Palestinian dialect), but write all code, comments, docs and
  commit messages in English.
- Before any code, explain the plan in 3 short lines, and explain the "why" behind it.
- Build in small steps he can test, not big files at once.
- Do not quiz him with test questions after a feature.
- Log what was done and why in `docs/devlog.md`, with the date.
- Use Python 3.12 via the `py -3.12` command, not `python`.
- Never put API keys or passwords in code. Keys go only in a `.env` file.
- Git commits and PRs must have only Mohammed as author: never add Co-Authored-By or "Generated with" lines.
- Kibo answers the user in English (camera answers, speech). Mohammed still gets Arabic explanations from Claude.

## Layout

- `voice/` speech-to-text and text-to-speech
- `vision/` camera and image handling
- `brain/` Claude API logic and decisions
- `face/` face screen animations and solution display
- `body/` ESP32 firmware (C++) and motor control
- `docs/` documentation and devlog
