import os
from pathlib import Path
import subprocess
from time import sleep
import threading
import warnings
from progressive_py.progress_bar import ProgressBar

warnings.filterwarnings("ignore")

from llms import (
    generate_scenes,
    generate_approach,
    generate_storyboard,
    generate_transcript,
    generate_manimscript
)
from storage import (
    STAGES,
    initialize_project,
    create_scene,
    load_project_meta,
    load_scene_meta,
    load_status,
    load_approach,
    load_transcript,
    load_storyboard,
    load_manimscript,
    save_transcript,
    save_storyboard,
    save_approach,
    save_manimscript
)

# Global flag to track stop request
should_stop = False

def listen_for_quit():
    global should_stop
    while not should_stop:
        user_input = input().strip().lower()
        if user_input == 'q':
            print("\n[!] Stop request received! Finishing current task before exiting...")
            should_stop = True
            break

project_user = input("Project: ")
folder = Path().cwd() / "Projects" / project_user

if not folder.exists(): 
    os.makedirs(folder)
    prompt = input("Prompt: ")
    scenes = generate_scenes(prompt)
    project = initialize_project(folder, project_user, prompt, scenes)
    project['scenes'] = scenes
else:
    project = load_project_meta(folder)
    scenes = project["scenes"]

created_scenes = []

for idx, s in enumerate(scenes):
    if s['status']: continue
    s_no = idx + 1
    meta, status = create_scene(folder, s_no, s['title'], s['duration'])
    created_scenes.append([meta, status])

# Start the keyboard listener background thread
input_thread = threading.Thread(target=listen_for_quit, daemon=True)
input_thread.start()
print("--> Press 'q' and hit Enter at any time to halt the pipeline after its current stage.")

for scene in created_scenes:
    if should_stop: break  # Stop before processing a new scene

    total_stages = 3

    meta = scene[0]
    status = scene[1]
    s_no = meta['number']

    pbar = ProgressBar({
            'txt_lf': f'Scene #{s_no} [{{percent:.1f}}%] [Generating {{stage}}] |',
            'txt_rt': '| Elapsed: {elapsed}',
            'tokens': {'stage': lambda p: [
                'Approach', 
                'Transcript',
                'Manimscript',
            ][p.current_iter - 1]}
        })
    
    previous_scenes = []
    previous_approaches = []
    previous_manimscripters = []
    next_scenes = []
    
    if s_no > 1:
        previous_scenes = [load_scene_meta(folder, i) for i in range(1, s_no)]
        previous_approaches = [load_approach(folder, i) for i in range(1, s_no)]
        previous_manimscripters = [load_manimscript(folder, i) for i in range(1, s_no)]
        
        previous_approaches.reverse()
        previous_manimscripters.reverse()
        
    if s_no < len(scenes):
        next_scenes = [load_scene_meta(folder, i) for i in range(s_no + 1, len(scenes) + 1)]
    
    # --- STAGE 1 ---
    pbar.update(1/total_stages, 1, total_stages)
    if not status[STAGES.approach]:
        approach = generate_approach(
                meta,
                [p['title'] for p in previous_scenes] if previous_scenes else [],
                [p['title'] for p in next_scenes] if next_scenes else [],
                previous_approaches[0:3] if previous_approaches else [],
            )
        save_approach(folder, s_no, approach)
        status[STAGES.approach] = True
        sleep(20)
    else:
        approach = load_approach(folder, s_no)
    if should_stop: break

    # --- STAGE 2 ---
    pbar.update(2/total_stages, 2, total_stages)
    if not status[STAGES.transcription]:
        transcript = generate_transcript(meta, approach)
        save_transcript(folder, s_no, transcript)
        status[STAGES.transcription] = True
        sleep(20)
    else:
        transcript = load_transcript(folder, s_no)
    if should_stop: break

    # # --- STAGE 3 ---
    # pbar.update(3/total_stages, 3, total_stages)
    # if not status[STAGES.storyboard]:
    #     storyboard = generate_storyboard(meta, approach, transcript, previous_storyboards[0] if previous_storyboards else "")
    #     save_storyboard(folder, s_no, storyboard)
    #     status[STAGES.storyboard] = True
    #     sleep(20)
    # else:
    #     storyboard = load_storyboard(folder, s_no)
    # if should_stop: break
    
    # --- STAGE 3 ---
    pbar.update(3/total_stages, 3, total_stages)
    if not status[STAGES.manimscript]:
        code = generate_manimscript(meta, transcript, previous_manimscripters[-1] if previous_manimscripters else [])
        save_manimscript(folder, s_no, code)
        status[STAGES.manimscript] = True
        sleep(20)
    if should_stop: break
    print()
    
    if not status[STAGES.render]:
        scene_file = Path('Projects')/folder/Path(f'scene_00{s_no}')/"scene.py"
        code = scene_file.read_text(encoding="utf-8").replace('&', '&amp;')
        temp_file = Path().cwd() / "_temp.py"
        HEADER = """import os
os.environ["PATH"] += os.pathsep + os.path.abspath("sox")
os.environ["PATH"] += os.pathsep + os.path.abspath("ffmpeg/bin")
os.environ["PATH"] += os.pathsep + r"C:\\Users\\Paradise Computers\\AppData\\Local\\Programs\\MiKTeX\\miktex\\bin\\x64"

    """
        temp_file.write_text(
            HEADER + "\n" + code,
            encoding="utf-8"
        )
        if should_stop: break

        subprocess.run(
            [
                "manim",
                "-pql",
                "_temp.py",
                f"Scene{s_no:03d}",
            ],
            check=True,
        )
        status[STAGES.render] = True
    if should_stop: break

if should_stop:
    print("\n[x] Pipeline execution paused successfully. You can safely resume later.")
else:
    print("\n[✓] All scenes processed successfully!")


