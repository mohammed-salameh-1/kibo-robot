# Kibo Devlog

## 2026-12-04 - Project foundation
- Created CLAUDE.md with project summary and working rules, so every session follows the same rules.
- Created `.venv` with Python 3.12 to keep project libraries isolated from the system Python.
- Created folders voice/, vision/, brain/, face/, body/, docs/ to separate each part of the robot.
- Added requirements.txt (anthropic, opencv-python, python-dotenv) and .env.example for the API key.

## 2026-12-04 - First feature: eyes + brain test (vision/ask_camera.py)
- Built a script that shows a live webcam preview; SPACE captures a photo, ESC quits.
- Photos are saved to vision/captures/ with a timestamp. The folder is in .gitignore because the photos are personal.
- Each photo is sent with a question (command-line argument, with a default) to claude-sonnet-5-5 using the anthropic SDK.
- The system prompt makes Claude answer in short Palestinian Arabic, like a friendly robot.
- The script prints the answer, response time, token counts and estimated cost. Sonnet 5.5 price used: $2 / $10 per 1M input / output tokens.
- API key is loaded from .env with python-dotenv; clear errors for a missing key, missing camera, and common API failures.
- Chose effort "medium" so replies are fast enough for a robot but still good at math. Thinking tokens count as output tokens, so max_tokens is 4000.
- Not done yet: server-side refusal fallbacks (the script only prints a message on refusal).

## 2026-12-05 - Rename to Kibo, English answers
- Renamed the project from Rafiq to Kibo: easy to pronounce in every language, has a tech meaning (Kibo = Cobot Robot), and works as a wake word ("Ki-bo").
- Changed the vision system prompt so Kibo answers in English instead of Palestinian Arabic (clear, short, friendly English).
- Commits now carry only the owner's name (no co-author trailers).

## 2026-12-05 - Repo renamed to kibo-robot
- The GitHub repo was renamed to kibo-robot; updated the git remote URL to match. No old links were found in the files.
- Added a "How this was built" section to README.md: states the design and decisions are mine and that Claude Code was used as an AI coding assistant.

## 2026-12-05 - Playful style and run instructions
- Changed line 34 of SYSTEM_PROMPT in vision/ask_camera.py to a "playful, funny robot style with a little joke". Tested with a handwritten quadratic equation: Kibo read it, solved it correctly (x = -2 or x = -3), and answered in English with a joke (3.1 s, about $0.003).
- Learned: `py -3.12 script.py` uses the global Python, which has no project libraries. Use `.venv\Scripts\python.exe` so the venv libraries (anthropic, opencv, dotenv) are found.
- Learned: in Git Bash (the `!` prefix in Claude Code) a backslash path like vision\ask_camera.py breaks; use forward slashes.
- Added a "Run" section to README.md with the venv command.

## 2026-12-05 - Kibo's ears: speech-to-text (voice/listen.py)
- Built voice/listen.py: ENTER starts recording from the microphone (sounddevice, 16 kHz mono), ENTER again stops it.
- Transcription runs locally with faster-whisper, model "small", English, CPU with int8. Local means no internet, no cost per sentence, and the voice never leaves the laptop. A commented line shows how to switch to the GPU (device="cuda", float16) later.
- Prints the text and how many seconds transcription took. Shows a clear error and exits if no microphone is found.
- Added faster-whisper, numpy and sounddevice to requirements.txt and installed them inside .venv.
- Tested without speech: mic detected, model loads, silence transcribed. Whisper invented the word "You" from pure silence, so I enabled vad_filter=True (drops silent parts); silence now returns an empty text.
- The first run downloads the "small" model (about 500 MB); later runs use the cached copy.
- Not done yet: live test with a real voice by the user, wake word, and sending the text to Claude.
