import subprocess
from pathlib import Path

from storage import list_scenes

HEADER = """import os

# ------------------------------------------------------------
# Add SoX and FFmpeg
# ------------------------------------------------------------
os.environ["PATH"] += os.pathsep + os.path.abspath("sox")
os.environ["PATH"] += os.pathsep + os.path.abspath("ffmpeg/bin")

"""

project = "Apple Fruit"

root = Path.cwd()
temp_file = root / "_temp.py"

for s_no, scene in enumerate(list_scenes(project)[1:], 1):
    print(scene, s_no)
    scene_file = scene.absolute() / "scene.py"

    code = scene_file.read_text(encoding="utf-8").replace('&', '&amp;')

    temp_file.write_text(
        HEADER + "\n" + code,
        encoding="utf-8"
    )

    subprocess.run(
        [
            "manim",
            "-pql",
            "_temp.py",
            f"Scene{s_no:03d}",
        ],
        check=True,
    )

# Cleanup once everything is finished
if temp_file.exists():
    temp_file.unlink()