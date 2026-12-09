# ClipMind | Video Editor with Automatic Captions

Upload an MP4 or MOV, preview it, and generate timestamped English subtitles with Whisper. Review the transcript, download an SRT, or export an MP4 with a selectable English subtitle track.

The FastAPI trimming endpoint also accepts a start time and duration. It checks the range against the source video before exporting a clip.

## Run locally
Use Python 3.12 and install FFmpeg (including ffprobe). On macOS, run `brew install ffmpeg` if needed.

From the repository directory:
```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn clipmind_ui_video:app --port 8002
```

Open http://127.0.0.1:8002/editor for captions, or http://127.0.0.1:8002/docs for trimming. The first caption request downloads the English Whisper tiny model. Use a recording with audible English speech.
