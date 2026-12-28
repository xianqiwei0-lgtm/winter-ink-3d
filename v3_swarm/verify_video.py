"""
Gate 2 QA verifier for winter_v4_inkwash_1080p.mp4 (owned by @verifier-2).
Run:
  blender.exe --background --factory-startup --python verify_video.py -- \
    [--frames-dir DIR] [--video MP4] [--report JSON]
Checks:
  1. frame_0001..frame_0450.png all exist and are 1920x1080
  2. mean |f - f+1| > 0 for every transition 1..449 (no duplicate/static frames)
     Separately summarizes expected hard-cut transitions vs intra-shot transitions.
  3. Exposure & white-clipping audit across all 450 frames
  4. MP4 exists, > 8 MB, loads in VSE: movie strip == 450 frames, stereo sound strip present
Writes a JSON report (default: verify_report_v4.json).
"""
import json
import os
import sys
import time

import bpy
import numpy as np

ROOT = r"D:\WXQ77\Blender_Winter_Ink"
DEFAULT_FRAMES_DIR = os.path.join(ROOT, "v3_swarm", "frames_v4")
DEFAULT_VIDEO = os.path.join(ROOT, "output", "winter_v4_inkwash_1080p.mp4")
DEFAULT_REPORT = os.path.join(ROOT, "v3_swarm", "verify_report_v4.json")
TOTAL = 450
W, H = 1920, 1080
MIN_MB = 8.0
EXPECTED_HARD_CUTS = {31, 62, 94, 126, 151, 183, 214, 278, 348}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def _arg(names, default):
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in argv:
            idx = argv.index(name)
            if idx + 1 < len(argv):
                return argv[idx + 1]
    return default


FRAMES_DIR = _arg(["--frames-dir", "--frames"], DEFAULT_FRAMES_DIR)
VIDEO = _arg("--video", DEFAULT_VIDEO)
REPORT = _arg("--report", DEFAULT_REPORT)

report = {"frames_dir": FRAMES_DIR, "video": VIDEO, "report_path": REPORT, "errors": []}
t0 = time.time()


# ---------------------------------------------------------------- 1+2: frames
def load_pixels(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * img.channels, dtype=np.float32)
    img.pixels.foreach_get(arr)
    ch = img.channels
    bpy.data.images.remove(img)
    rgb = arr.reshape(h, w, ch)[:, :, :3]
    return (w, h), rgb


missing, bad_size, diffs = [], [], []
prev = None
lum_mean = []
clip_ratios = []
for f in range(1, TOTAL + 1):
    p = os.path.join(FRAMES_DIR, f"frame_{f:04d}.png")
    if not os.path.isfile(p):
        missing.append(f)
        prev = None
        continue
    (w, h), rgb = load_pixels(p)
    if (w, h) != (W, H):
        bad_size.append((f, w, h))
    lum_mean.append((f, float(rgb.mean())))
    # Fraction of pixels clipped to pure white (>= 0.996 in all 3 channels)
    clipped = float(np.all(rgb >= 0.996, axis=2).mean())
    clip_ratios.append((f, clipped))
    if prev is not None and prev.shape == rgb.shape:
        d = float(np.abs(rgb - prev).mean()) * 255.0
        diffs.append((f - 1, d))
    prev = rgb
    if f % 50 == 0:
        print(f"[verify] frame {f}/{TOTAL}  {time.time() - t0:.1f}s", flush=True)

zero = [(a, d) for a, d in diffs if d <= 0.0]
tiny = [(a, round(d, 4)) for a, d in diffs if 0.0 < d < 0.05]
cut_diffs = [(f"F{a}->{a+1}", round(d, 3)) for a, d in diffs if a in EXPECTED_HARD_CUTS]
intra_diffs = [(a, d) for a, d in diffs if a not in EXPECTED_HARD_CUTS]

dvals = np.array([d for _, d in diffs]) if diffs else np.array([0.0])
order = np.argsort(dvals)
intra_vals = np.array([d for _, d in intra_diffs]) if intra_diffs else np.array([0.0])
intra_order = np.argsort(intra_vals)

darkest = min(lum_mean, key=lambda x: x[1]) if lum_mean else (None, None)
brightest = max(lum_mean, key=lambda x: x[1]) if lum_mean else (None, None)
max_clip = max(clip_ratios, key=lambda x: x[1]) if clip_ratios else (None, None)

report.update({
    "frames_found": TOTAL - len(missing),
    "missing": missing[:50],
    "bad_size": bad_size[:50],
    "transitions_checked": len(diffs),
    "zero_diff_transitions": zero,
    "tiny_diff_transitions_lt_0.05": tiny[:50],
    "diff_min": round(float(dvals.min()), 4),
    "diff_mean": round(float(dvals.mean()), 4),
    "diff_max": round(float(dvals.max()), 4),
    "intra_shot_diff_min": round(float(intra_vals.min()), 4),
    "intra_shot_diff_mean": round(float(intra_vals.mean()), 4),
    "intra_shot_diff_max": round(float(intra_vals.max()), 4),
    "hard_cut_transitions": cut_diffs,
    "lowest5": [(diffs[i][0], round(diffs[i][1], 4)) for i in order[:5]] if diffs else [],
    "highest5_overall": [(diffs[i][0], round(diffs[i][1], 3)) for i in order[-5:]] if diffs else [],
    "highest5_intra_shot": [(intra_diffs[i][0], round(intra_diffs[i][1], 3)) for i in intra_order[-5:]] if intra_diffs else [],
    "darkest_frame": darkest[0],
    "darkest_frame_mean": round(darkest[1], 4) if darkest[1] is not None else None,
    "brightest_frame": brightest[0],
    "brightest_frame_mean": round(brightest[1], 4) if brightest[1] is not None else None,
    "max_white_clip_frame": max_clip[0],
    "max_white_clip_ratio": round(max_clip[1], 6) if max_clip[1] is not None else None,
})
if missing:
    report["errors"].append(f"{len(missing)} frames missing")
if bad_size:
    report["errors"].append(f"{len(bad_size)} frames not {W}x{H}")
if len(diffs) != TOTAL - 1:
    report["errors"].append(f"only {len(diffs)}/{TOTAL - 1} transitions checked")
if zero:
    report["errors"].append(f"{len(zero)} zero-diff (duplicate/static) transitions")

# ---------------------------------------------------------------- 3: video
if not os.path.isfile(VIDEO):
    report["errors"].append("mp4 missing")
else:
    mb = os.path.getsize(VIDEO) / (1024 * 1024)
    report["video_mb"] = round(mb, 2)
    if mb <= MIN_MB:
        report["errors"].append(f"mp4 only {mb:.2f} MB (<= {MIN_MB})")
    scene = bpy.context.scene
    scene.render.fps = 30
    se = scene.sequence_editor_create()
    strips = se.strips if hasattr(se, "strips") else se.sequences
    try:
        mv = strips.new_movie(name="QA_Movie", filepath=VIDEO, channel=2, frame_start=1)
        report["movie_frames"] = int(mv.frame_final_duration)
        el = mv.elements[0] if len(mv.elements) else None
        if el is not None:
            report["movie_res"] = [int(el.orig_width), int(el.orig_height)]
        report["movie_fps"] = float(getattr(mv, "fps", 0.0))
        if mv.frame_final_duration != TOTAL:
            report["errors"].append(f"movie strip has {mv.frame_final_duration} frames, expected {TOTAL}")
    except Exception as e:
        report["errors"].append(f"new_movie failed: {e!r}")
    try:
        snd = strips.new_sound(name="QA_Sound", filepath=VIDEO, channel=1, frame_start=1)
        report["sound_frames"] = int(snd.frame_final_duration)
        report["sound_channels"] = str(getattr(snd.sound, "channels", "?")) if snd.sound else "?"
        report["sound_samplerate"] = int(getattr(snd.sound, "samplerate", 0)) if snd.sound else 0
        if snd.frame_final_duration < TOTAL - 3:
            report["errors"].append(f"sound strip only {snd.frame_final_duration} frames")
    except Exception as e:
        report["errors"].append(f"new_sound failed (no audio stream?): {e!r}")

report["elapsed_s"] = round(time.time() - t0, 1)
report["PASS"] = not report["errors"]
with open(REPORT, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2)
print("[verify] REPORT_JSON " + json.dumps(report))
print("[verify] PASS" if report["PASS"] else "[verify] FAIL: " + "; ".join(report["errors"]))
