import subprocess
from pathlib import Path
def get_video_duration(video_path):
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())
def trim_video(input_path, output_path, start_time, duration):
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Video not found: {input_path}")
    if start_time < 0:
        raise ValueError("Start time cannot be negative")
    if duration <= 0:
        raise ValueError("Duration must be greater than zero")
    video_duration = get_video_duration(input_path)
    end_time = start_time + duration
    if end_time > video_duration:
        raise ValueError(
            f"Requested end time ({end_time}s) exceeds "
            f"video duration ({video_duration}s)"
        )
    command = [
            "ffmpeg",
            "-y",
            "-i", str(input_path),
            "-ss", str(start_time),
            "-t", str(duration),
            "-c:v", "libx264",
            "-c:a", "aac",
            str(output_path)
        ]
    subprocess.run(command, check=True)
    
    return output_path
if __name__ == "__main__":
    result = trim_video(
        "videos/input.mp4",
        "videos/trimmed.mp4",
        5,
        10
    )

    print(f"Video saved: {result}")