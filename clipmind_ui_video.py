from fastapi.responses import HTMLResponse
from main import app


@app.get("/editor", response_class=HTMLResponse)
def editor():
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ClipMind | Video captions</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f5f0;color:#172c29;font:16px/1.5 system-ui}main{max-width:700px;margin:8vh auto;padding:32px;background:white;border:1px solid #d8e0da;border-radius:16px}h1{font-size:2.6rem;margin:0}label{display:block;font-weight:650;margin-bottom:8px}input{max-width:100%}button,a{display:inline-block;background:#195f54;color:white;padding:10px 17px;border:0;border-radius:7px;font:inherit;cursor:pointer}button:disabled{opacity:.55}video{width:100%;max-height:280px;background:#172c29;margin-top:16px}pre{white-space:pre-wrap;font:inherit;max-height:240px;overflow:auto}[hidden]{display:none}
</style><main><h1>ClipMind</h1><p>Generate English subtitles for your video.</p>
<form><label for="file">Choose an MP4 or MOV with speech</label><input id="file" type="file" required accept=".mp4,.mov">
<video controls hidden></video><p><button>Generate captions</button></p></form>
<p id="status" role="status"></p><a hidden>Download subtitles (.srt)</a> <a id="mp4" hidden>Download captioned video (.mp4)</a><pre></pre></main>
<script>
const pick = document.querySelector('input'), video = document.querySelector('video');
const button = document.querySelector('button'), link = document.querySelector('a');
const statusLine = document.querySelector('#status'), preview = document.querySelector('pre');
const mp4 = document.querySelector('#mp4');
function clearResult() {
  mp4.hidden = true; mp4.removeAttribute('href');
  if (link.hasAttribute('href')) URL.revokeObjectURL(link.href);
  link.removeAttribute('href'); link.hidden = true; preview.textContent = ''; statusLine.textContent = '';
}
pick.onchange = () => {
  clearResult();
  if (video.hasAttribute('src')) URL.revokeObjectURL(video.src);
  video.hidden = !pick.files.length;
  if (pick.files.length) video.src = URL.createObjectURL(pick.files[0]);
};
async function checked(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(problem.detail || 'Request failed (' + response.status + ')');
  }
  return response;
}
document.querySelector('form').onsubmit = async event => {
  event.preventDefault(); clearResult();
  const file = pick.files[0]; pick.disabled = button.disabled = true;
  try {
    statusLine.textContent = 'Uploading video…';
    const body = new FormData();
    const type = file.name.toLowerCase().endsWith('.mov') ? 'video/quicktime' : 'video/mp4';
    body.append('file', file.slice(0, file.size, type), file.name);
    const upload = await (await checked('/videos/upload', {method:'POST', body})).json();
    statusLine.textContent = 'Generating subtitles…';
    const result = await checked('/videos/' + encodeURIComponent(upload.video_id) + '/captions', {method:'POST'});
    const subtitles = await result.blob();
    preview.textContent = await subtitles.text();
    link.href = URL.createObjectURL(subtitles); link.download = file.name.replace(/\\.[^.]+$/, '') + '.srt';
    mp4.href = '/videos/' + encodeURIComponent(upload.video_id) + '/captioned.mp4'; mp4.hidden = false;
    link.hidden = false; statusLine.textContent = 'Subtitles ready.';
  } catch (error) { statusLine.textContent = error.message; }
  finally { pick.disabled = button.disabled = false; }
};
</script></html>"""


import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from fastapi import HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask


@app.get("/videos/{video_id}/captioned.mp4")
def download_captioned_video(video_id: UUID):
    folder = Path("videos")
    source = next((path for path in (folder / "uploads").glob(video_id.hex + ".*")
                   if path.suffix.lower() in {".mp4", ".mov"}), None)
    captions = max(folder.glob(video_id.hex + "-*.srt"),
                   key=lambda path: path.stat().st_mtime, default=None)
    if source is None or captions is None:
        raise HTTPException(404, "Upload the video and generate captions first.")

    temp = TemporaryDirectory()
    output = Path(temp.name) / "captioned.mp4"
    try:
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-i", str(source), "-i", str(captions),
            "-map", "0:v:0", "-map", "0:a:0?", "-map", "1:s:0",
            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-disposition:s:0", "default", "-movflags", "+faststart", str(output)
        ], check=True)
        return FileResponse(output, media_type="video/mp4", filename="ClipMind-captioned.mp4",
                            background=BackgroundTask(temp.cleanup))
    except Exception:
        temp.cleanup()
        raise
