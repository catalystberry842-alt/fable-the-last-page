"""
Parallel 24fps Theatrical Film Renderer, FFmpeg Muxer, and Single Self-Contained HTML Packager
for "THE LAST PAGE" (Fable 5.5 Launch Film, 60.0 seconds = 1,440 frames @ 1280x688).
"""
import base64
import multiprocessing as mp
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import FPS, W_FILM, H_FILM

OUT_DIR = "/home/antigravity/fable_film/out"
FRAMES_DIR = "/home/antigravity/fable_film/frames"
AUDIO_WAV = "/home/antigravity/fable_film/audio/soundtrack_60s.wav"
MP4_PATH = os.path.join(OUT_DIR, "the-last-page.mp4")
HTML_PATH = os.path.join(OUT_DIR, "the-last-page.html")

# Exact 60.0s shot timetable (1440 frames @ 24fps)
SHOT_SCHEDULE = [
    # (shot_num, start_frame, count)
    (1, 0,    168),  # 0:00 - 0:07 (7s) Before Dawn
    (2, 168,  168),  # 0:07 - 0:14 (7s) The Reading Hall
    (3, 336,  96),   # 0:14 - 0:18 (4s) The Fox
    (4, 432,  168),  # 0:18 - 0:25 (7s) The Blank Book
    (5, 600,  168),  # 0:25 - 0:32 (7s) The Library Stirs
    (6, 768,  168),  # 0:32 - 0:39 (7s) The Pages Burst
    (7, 936,  120),  # 0:39 - 0:44 (5s) Sunrise
    (8, 1056, 192),  # 0:44 - 0:52 (8s) The Great Bird
    (9, 1248, 192),  # 0:52 - 1:00 (8s) The Last Page
]


def _render_chunk(args):
    shot_num, global_start, local_start, local_end, shot_total = args
    # Limit OpenMP threads per worker so multiprocessing scales cleanly without contention
    os.environ["OMP_NUM_THREADS"] = "2"
    if shot_num <= 3:
        from shots_1_3 import render_shot1, render_shot2, render_shot3
        fn = {1: render_shot1, 2: render_shot2, 3: render_shot3}[shot_num]
    elif shot_num <= 6:
        from shots_4_6 import render_shot4, render_shot5, render_shot6
        fn = {4: render_shot4, 5: render_shot5, 6: render_shot6}[shot_num]
    else:
        from shots_7_9 import render_shot7, render_shot8, render_shot9
        fn = {7: render_shot7, 8: render_shot8, 9: render_shot9}[shot_num]

    t0 = time.time()
    for lf in range(local_start, local_end):
        gf = global_start + lf
        out_p = os.path.join(FRAMES_DIR, f"frame_{gf:04d}.png")
        c = fn(lf, shot_total)
        c.save_png(out_p)
    dt = time.time() - t0
    return (shot_num, local_start, local_end, dt)


def render_all_frames():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    n_cpus = max(1, os.cpu_count() or 4)
    # Split each shot into chunks so all cores stay busy while minimizing background re-paints
    workers = min(n_cpus, 8)
    chunks = []
    for shot_num, g_start, count in SHOT_SCHEDULE:
        # 1 chunk for small shots, 2 chunks for longer shots
        n_splits = 2 if count >= 160 else 1
        step = (count + n_splits - 1) // n_splits
        for s0 in range(0, count, step):
            s1 = min(count, s0 + step)
            chunks.append((shot_num, g_start, s0, s1, count))

    print(f"Rendering 1,440 frames ({W_FILM}x{H_FILM} @ {FPS}fps) across {workers} workers ({len(chunks)} chunks)...")
    t0 = time.time()
    with mp.Pool(processes=workers) as pool:
        for shot_num, s0, s1, dt in pool.imap_unordered(_render_chunk, chunks):
            print(f"  Shot {shot_num} [{s0:3d}..{s1:3d}] done in {dt:.1f}s", flush=True)
    print(f"All 1,440 frames rendered in {time.time() - t0:.1f}s!")


def encode_mp4():
    print("Encoding theatrical H.264 MP4 + 192kbps stereo AAC soundtrack...")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
        "-i", AUDIO_WAV,
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level", "4.0",
        "-pix_fmt", "yuv420p",
        "-crf", "19",
        "-preset", "medium",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-shortest",
        "-movflags", "+faststart",
        MP4_PATH
    ]
    subprocess.run(cmd, check=True)
    sz_mb = os.path.getsize(MP4_PATH) / (1024 * 1024)
    print(f"Encoded {MP4_PATH} ({sz_mb:.2f} MB)")


def package_html():
    print("Packaging single self-contained cinema HTML file...")
    with open(MP4_PATH, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Last Page</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 100%;
    height: 100%;
    background: #000;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    user-select: none;
    -webkit-user-select: none;
  }}
  .cinema {{
    position: relative;
    width: 100vw;
    height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #000;
  }}
  .frame {{
    position: relative;
    width: min(100vw, calc(100vh * 1280 / 688));
    height: min(100vh, calc(100vw * 688 / 1280));
    background: #000;
    overflow: hidden;
  }}
  video {{
    width: 100%;
    height: 100%;
    display: block;
    background: #000;
    object-fit: contain;
  }}
  .play-btn {{
    position: absolute;
    inset: 0;
    margin: auto;
    width: 72px;
    height: 72px;
    border-radius: 50%;
    border: 1px solid rgba(244, 236, 222, 0.32);
    background: rgba(12, 10, 14, 0.42);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: opacity 0.7s ease, transform 0.35s ease, border-color 0.35s ease, background 0.35s ease;
    outline: none;
    -webkit-tap-highlight-color: transparent;
  }}
  .play-btn:hover {{
    border-color: rgba(248, 240, 226, 0.72);
    background: rgba(20, 18, 22, 0.58);
    transform: scale(1.04);
  }}
  .play-btn svg {{
    width: 22px;
    height: 22px;
    margin-left: 3px;
    fill: rgba(244, 236, 222, 0.78);
    transition: fill 0.35s ease;
  }}
  .play-btn:hover svg {{
    fill: rgba(255, 250, 240, 0.96);
  }}
  .play-btn.hidden {{
    opacity: 0;
    pointer-events: none;
  }}
</style>
</head>
<body>
  <div class="cinema">
    <div class="frame" id="frame">
      <video id="film" playsinline preload="auto">
        <source src="data:video/mp4;base64,{b64}" type="video/mp4">
      </video>
      <button class="play-btn" id="playBtn" aria-label="Play">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <polygon points="6,4 20,12 6,20"></polygon>
        </svg>
      </button>
    </div>
  </div>
<script>
  const video = document.getElementById('film');
  const btn = document.getElementById('playBtn');
  const frame = document.getElementById('frame');

  function startFilm() {{
    if (video.ended) video.currentTime = 0;
    video.play().then(() => {{
      btn.classList.add('hidden');
    }}).catch(() => {{}});
  }}

  btn.addEventListener('click', (e) => {{
    e.stopPropagation();
    startFilm();
  }});

  frame.addEventListener('click', () => {{
    if (video.paused || video.ended) {{
      startFilm();
    }} else {{
      video.pause();
      btn.classList.remove('hidden');
    }}
  }});

  video.addEventListener('ended', () => {{
    setTimeout(() => {{
      if (video.ended) btn.classList.remove('hidden');
    }}, 1200);
  }});

  window.addEventListener('keydown', (e) => {{
    if (e.code === 'Space') {{
      e.preventDefault();
      if (video.paused || video.ended) startFilm();
      else {{ video.pause(); btn.classList.remove('hidden'); }}
    }}
  }});
</script>
</body>
</html>
"""
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    sz_mb = os.path.getsize(HTML_PATH) / (1024 * 1024)
    print(f"Packaged single self-contained cinema HTML: {HTML_PATH} ({sz_mb:.2f} MB)")


if __name__ == "__main__":
    render_all_frames()
    encode_mp4()
    package_html()
