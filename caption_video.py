import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import numpy as np
from faster_whisper import WhisperModel


def timestamp(seconds):
    minutes, ms = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


video = Path(sys.argv[1])
if not video.is_file():
    raise SystemExit("No recording selected in this Terminal tab.")

print("Reading audio from", video.name, flush=True)
audio_bytes = subprocess.check_output([
    "ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:0",
    "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"
])
audio = np.frombuffer(audio_bytes, dtype="<f4").copy()
if not audio.size:
    raise SystemExit("The audio track is empty.")

print("Generating captions...", flush=True)
model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
segments, _ = model.transcribe(audio, language="en", vad_filter=True)

captions = []
for segment in segments:
    words = segment.text.strip()
    if words:
        timing = f"{timestamp(segment.start)} --> {timestamp(segment.end)}"
        print(timing, words, flush=True)
        captions.append(f"{len(captions) + 1}\n{timing}\n{words}")

if not captions:
    raise SystemExit("No speech detected in this recording.")

output = Path("videos") / f"{video.stem}-{uuid4().hex[:8]}.srt"
output.write_text("\n\n".join(captions) + "\n", encoding="utf-8")
print("Captions saved to", output.resolve())
