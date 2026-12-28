"""
Reusable Music Beat Analyzer -> beats.json
Usage (with Blender's bundled Python, zero extra installs):
  blender --background --factory-startup --python analyze_music.py -- your_song.wav [duration_sec]
Supports .wav directly (and any .mp3/.m4a if converted to .wav or via Blender aud/VSE).
"""
import json
import os
import sys
import wave
import numpy as np

def analyze_wav(wav_path, out_json, fps=30, max_duration=15.0):
    with wave.open(wav_path, "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(int(sr * max_duration))
    dtype = np.int16 if sw == 2 else np.uint8
    data = np.frombuffer(raw, dtype=dtype).astype(np.float64)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    data /= (32768.0 if sw == 2 else 128.0)

    duration = min(max_duration, len(data) / sr)
    total_frames = int(round(duration * fps))
    hop = max(1, sr // fps)

    # Frame RMS energy & spectral-flux-like onset detection
    energy = []
    for f in range(total_frames):
        seg = data[f * hop : (f + 1) * hop]
        energy.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
    max_e = max(energy) or 1.0
    energy_norm = [round(e / max_e, 4) for e in energy]

    # Simple onset peaks (positive energy jump)
    flux = [max(0.0, energy_norm[i] - energy_norm[i - 1]) if i > 0 else 0.0 for i in range(total_frames)]
    thresh = float(np.mean(flux) + 1.15 * np.std(flux))
    events = []
    min_gap_frames = int(0.45 * fps)
    last_f = -min_gap_frames
    for i, fl in enumerate(flux):
        if fl >= thresh and (i - last_f) >= min_gap_frames and energy_norm[i] > 0.25:
            events.append({
                "time": round(i / fps, 3),
                "frame": i,
                "type": "impact" if energy_norm[i] > 0.75 else "drum",
                "strength": round(min(1.0, energy_norm[i]), 3),
                "label": f"auto_beat_{len(events)+1}",
            })
            last_f = i

    out = {
        "audio_path": os.path.abspath(wav_path),
        "fps": fps,
        "duration": round(duration, 2),
        "total_frames": total_frames,
        "events": events,
        "frame_energy": energy_norm,
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Analyzed {wav_path} -> {len(events)} beat events saved to {out_json}")

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    if not argv:
        print("Pass a .wav file path after --")
        sys.exit(1)
    wav_in = argv[0]
    dur = float(argv[1]) if len(argv) > 1 else 15.0
    out_j = os.path.join(os.path.dirname(os.path.abspath(wav_in)), "beats.json")
    analyze_wav(wav_in, out_j, fps=30, max_duration=dur)
