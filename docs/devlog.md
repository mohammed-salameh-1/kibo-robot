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

## 2026-12-05 - Whisper learns the name "Kibo" + Kibo's voice (voice/speak.py)
- voice/listen.py: Whisper heard "Keepo" or "people" because it guesses words by how common they are. Added initial_prompt ("Hello Kibo. Kibo is a friendly home robot.") and hotwords="Kibo" so the name is expected. Not tested with a real voice yet.
- Built voice/speak.py: turns English text into speech locally with Piper TTS, voice en_US-amy-medium (friendly, clear, medium size). Text comes from the command line, default "Hello! I am Kibo, your robot friend."
- Piper runs on the CPU and is fast: about 3.8 seconds of audio generated in 0.2 seconds. The script prints this time, then plays the audio with sounddevice.
- Voice files live in models/ (about 63 MB). Added models/ to .gitignore because the files are large and can be downloaded again with the command in the speak.py docstring.
- Clear errors: missing voice file (prints the download command) and audio playback failure.
- Added piper-tts to requirements.txt and installed it in .venv. Piper 1.9 renamed its import to piper_tts.
- Not done yet: connecting ears -> Claude -> voice into one loop, and trying other voices.

## 2026-12-05 - First real conversation (kibo.py)
- Built kibo.py in the project root. Loop: ENTER to record -> faster-whisper transcribes -> Claude answers -> Piper speaks. Whisper and the Piper voice load once at startup, so each turn is fast.
- Memory: the API remembers nothing, so kibo.py keeps a `history` list and resends it with every question. It keeps only the last 10 exchanges to keep cost small. An exchange is saved only after Claude answers successfully.
- Models: claude-haiku-5-5 for normal talk (effort "low" for speed, max_tokens 2000). If the text matches "look" or "what do you see", it takes a webcam photo and uses claude-sonnet-5-5 (effort "medium", max_tokens 4000). Thinking tokens count inside max_tokens, so I left room.
- The system prompt asks for 1-3 spoken sentences with no markdown or emojis, because the text is read aloud.
- Photos are not stored in the history (resending images every turn is expensive); the history only notes "I showed you a camera photo".
- Each answer prints listen / think / speak seconds, tokens and cost. Prices (per 1M tokens): Haiku 5.5 $0.10 in / $0.50 out, Sonnet 5.5 $2 / $10.
- Refactor, without breaking ask_camera.py: added capture_photo() (opens the camera, skips 10 warm-up frames, saves one photo, closes it) and gave estimate_cost() optional price arguments (default is still Sonnet). voice/listen.py and voice/speak.py already had reusable functions, so they were not changed.
- Tested without a real voice: scripted sentences through the real Claude and Piper (it remembered "green" on the next question, "goodbye" exits), and Sonnet solved a synthetic "12 + 30 = ?" image. A normal turn cost about $0.00003.
- Found: the webcam photo was very dark (mean brightness 15/255, the same with 60 warm-up frames), so the camera was probably covered or the room was dark. Needs a check with good light.
- Not done yet: live test with a real voice, wake word instead of ENTER, refusal fallbacks (a refusal just makes Kibo say sorry), and a face display.

## 2026-12-05 - Fix dark "look" photos: time-based camera warm-up
- Problem: kibo.py's "look" photo was dark (brightness 15/255), while the live preview in ask_camera.py looked fine in the same room.
- Measured the webcam frame by frame: with DirectShow (cv2.CAP_DSHOW, already used by open_camera) and also with MSMF, the image was bright (about 140-170) from the first frame, and the auto-exposure keeps drifting by about 20 levels. So a fixed number of frames was a weak way to wait, and the earlier dark photos were probably a moment when the camera saw a dark scene or was not ready. I could not reproduce the dark photo afterwards, so the exact cause is not proven.
- Rewrote capture_photo() in vision/ask_camera.py to be robust anyway:
  - warms up by time (WARMUP_SECONDS = 1.5), not by frame count;
  - checks the average brightness of the last frame; if it is below DARK_THRESHOLD (40/255) it keeps reading for up to MAX_EXTRA_SECONDS (3 s) more;
  - if it never gets bright, it saves the brightest frame it saw and prints a warning ("Is the camera covered, or the room too dark?") instead of silently sending a black photo to Claude;
  - optional preview=True shows the live image in a small window with "Hold still, taking a photo..." so you can aim. kibo.py turns it on with SHOW_CAMERA_PREVIEW = True.
- Tested: normal photo takes 2.3 s (brightness 136) with and without preview; a simulated "always dark" scene waited the extra 3 s, printed the warning and saved the brightest frame.
- Not done yet: lock the exposure manually if the drifting brightness becomes a problem.
