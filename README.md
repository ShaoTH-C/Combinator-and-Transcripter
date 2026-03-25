# Combinator & Transcriber

A desktop tool for merging documents into PDFs and transcribing audio to text.

## What it does

**Document Combiner** — Drag in PDFs, Word docs, LaTeX, text files, etc. and combine them into one (or more) PDFs. PDF pages are merged natively so images, fonts, and layout stay intact. Set a max word count and it'll auto-split into multiple files. Each document gets a small filename banner at the top of its first page so you can tell them apart.

**Audio Transcriber** — Feed it audio files (MP3, WAV, M4A, FLAC, etc.) and get back a transcript as both `.txt` and `.pdf`. Uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) under the hood — pick a model size from tiny (~75 MB) to large-v3 (~3 GB) depending on how much accuracy you need. Uses GPU if available, CPU otherwise.

## Install

Requires Python 3.10+.

```bash
pip install -r requirements.txt

# For audio transcription:
pip install faster-whisper
```

## Run

```bash
python main.py
```

Or on Windows, double-click `run.bat`.

## Quick guide

**Combining:** Add files → name your output → set max words → pick output folder → hit Combine.

**Transcribing:** Add audio files → pick a Whisper model → pick output folder → hit Transcribe. The model downloads automatically on first use.

Settings (output dirs, model choice, model location) are saved between sessions.

## Build executable

```bash
pip install pyinstaller
pyinstaller build.spec
```

The Whisper model isn't bundled — it downloads on first use.
