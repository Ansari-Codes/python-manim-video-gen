from pathlib import Path
import subprocess
import re

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

FFMPEG = Path("ffmpeg/bin/ffmpeg.exe")

VIDEO_DIR = Path(
    r"C:\Users\Paradise Computers\Desktop\AbuBakr\Automation - Copy\media\videos\_temp\480p15"
)

OUTPUT = VIDEO_DIR / "final_video.mp4"

# ------------------------------------------------------------
# Find Scene videos
# ------------------------------------------------------------

videos = list(VIDEO_DIR.glob("Scene*.mp4"))

def scene_number(path: Path):
    m = re.search(r"Scene(\d+)", path.stem)
    return int(m.group(1)) if m else 999999

videos.sort(key=scene_number)

if not videos:
    raise FileNotFoundError("No Scene*.mp4 files found.")

# ------------------------------------------------------------
# Create concat list
# ------------------------------------------------------------

concat_file = VIDEO_DIR / "concat.txt"

with open(concat_file, "w", encoding="utf-8") as f:
    for video in videos:
        # FFmpeg expects forward slashes
        path = video.resolve().as_posix()
        f.write(f"file '{path}'\n")

# ------------------------------------------------------------
# Merge videos
# ------------------------------------------------------------

subprocess.run(
    [
        str(FFMPEG),
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-c",
        "copy",
        str(OUTPUT),
    ],
    check=True,
)

print(f"\nDone!\nSaved to:\n{OUTPUT}")