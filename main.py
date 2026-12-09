from fastapi import FastAPI , HTTPException,UploadFile, File
from pydantic import BaseModel, Field
from video_processor import trim_video
from pathlib import Path
from uuid import uuid4,UUID
from fastapi.responses import FileResponse
import shutil
app = FastAPI()
class TrimRequest(BaseModel):
    video_id: str
    start_time: float = Field(ge=0)
    duration: float = Field(gt=0)
@app.get("/")
def home():
    return {"message": "Welcome to ClipMind AI"}
@app.post("/videos/trim")
def trim_video_endpoint(request: TrimRequest):
    try:
        video_id = UUID(request.video_id).hex

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID"
        )

    matches = [
        path for path in UPLOAD_DIR.iterdir()
        if path.is_file()
        and path.stem == video_id
        and path.suffix.lower() in (".mp4", ".mov")
    ]

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Uploaded video not found"
        )

    input_path = matches[0]

    output_path = Path("videos") / f"{video_id}_trimmed.mp4"

    try:
        output = trim_video(
            input_path,
            output_path,
            request.start_time,
            request.duration
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error
    return {
        "message": "Video trimmed successfully",
        "output_file": str(output)
    }
UPLOAD_DIR = Path("videos/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.post("/videos/upload")
def upload_video(file: UploadFile = File(...)):

    if file.content_type not in ("video/mp4", "video/quicktime"):
        raise HTTPException(
            status_code=400,
            detail="Only MP4 and MOV videos are supported"
        )

    extension = (
        ".mp4" if file.content_type == "video/mp4"
        else ".mov"
    )

    video_id = uuid4().hex
    filename = f"{video_id}{extension}"

    file_path = UPLOAD_DIR / filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file.file.close()

    return {
        "message": "Video uploaded successfully",
        "video_id": video_id,
        "filename": filename
    }
@app.get("/videos/download/{video_id}")
def download_video(video_id: str):

    try:
        video_id = UUID(video_id).hex
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID"
        )

    file_path = Path("videos") / f"{video_id}_trimmed.mp4"

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Edited video not found"
        )

    return FileResponse(
        path=file_path,
        media_type="video/mp4",
        filename=f"{video_id}_trimmed.mp4"
    )

@app.post("/videos/{video_id}/captions", response_class=FileResponse)
def generate_captions(video_id: UUID):
    import subprocess
    import sys

    project = Path(__file__).resolve().parent
    uploads = project / "videos" / "uploads"
    video = next(
        (path for path in uploads.glob(f"{video_id.hex}.*")
         if path.suffix.lower() in (".mp4", ".mov")),
        None,
    )
    if video is None:
        raise HTTPException(404, "Uploaded video not found.")

    result = subprocess.run(
        [sys.executable, str(project / "caption_video.py"), str(video)],
        cwd=project,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        if "matches no streams" in result.stderr:
            raise HTTPException(400, "This video has no audio track.")
        if "No speech detected" in result.stderr:
            raise HTTPException(400, "No speech detected in this recording.")
        raise HTTPException(500, "Caption generation failed. " +
                            result.stderr.strip()[-500:])

    for line in reversed(result.stdout.splitlines()):
        if line.startswith("Captions saved to "):
            subtitle = Path(line.removeprefix("Captions saved to "))
            if subtitle.is_file():
                return FileResponse(subtitle, media_type="application/x-subrip",
                                    filename=f"{video_id.hex}.srt")

    raise HTTPException(500, "The caption script did not return a subtitle file.")
