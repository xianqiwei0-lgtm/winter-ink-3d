import json
import math
import os
import wave
import numpy as np

OUT_DIR = r"D:\WXQ77\Blender_Winter_Ink\audio"
os.makedirs(OUT_DIR, exist_ok=True)

SR = 44100
DURATION = 15.0
FPS = 30
TOTAL_FRAMES = int(DURATION * FPS)  # 450 frames
N = int(SR * DURATION)
t = np.linspace(0.0, DURATION, N, endpoint=False)

rng = np.random.default_rng(2026)

# Musical structure (120 BPM, D minor cinematic winter feel)
# Beat events driving BOTH audio synthesis AND Blender animation!
events = [
    {"time": 1.50, "frame": 45,  "type": "pulse",   "strength": 0.35, "label": "subtle_lantern_pulse"},
    {"time": 2.50, "frame": 75,  "type": "riser",   "strength": 0.65, "label": "pre_drop_swell"},
    {"time": 3.00, "frame": 90,  "type": "impact",  "strength": 1.00, "label": "wave1_boat_bloom"},
    {"time": 4.00, "frame": 120, "type": "drum",    "strength": 0.60, "label": "mid_drum_1"},
    {"time": 5.00, "frame": 150, "type": "impact",  "strength": 0.90, "label": "wave2_cabin_warmth"},
    {"time": 6.00, "frame": 180, "type": "drum",    "strength": 0.55, "label": "mid_drum_2"},
    {"time": 7.00, "frame": 210, "type": "drum",    "strength": 0.78, "label": "forest_whip_hit"},
    {"time": 8.00, "frame": 240, "type": "drum",    "strength": 0.65, "label": "build_hit_1"},
    {"time": 8.75, "frame": 262, "type": "drum",    "strength": 0.75, "label": "build_hit_2"},
    {"time": 9.50, "frame": 285, "type": "climax",  "strength": 1.00, "label": "wave3_aurora_climax"},
    {"time": 11.00,"frame": 330, "type": "drum",    "strength": 0.70, "label": "soar_hit"},
    {"time": 12.50,"frame": 375, "type": "resolve", "strength": 0.65, "label": "final_chord"},
]

stereo = np.zeros((N, 2), dtype=np.float64)

def add_stereo(sig_l, sig_r, start_sec):
    idx = int(start_sec * SR)
    end = min(N, idx + len(sig_l))
    if end > idx:
        stereo[idx:end, 0] += sig_l[:end - idx]
        stereo[idx:end, 1] += sig_r[:end - idx]

# 1. Soft winter wind ambiance (band-passed noise)
white = rng.standard_normal(N)
# Simple moving average + difference filter for airy wind
win1 = np.convolve(white, np.ones(180) / 180.0, mode="same")
win2 = np.convolve(white, np.ones(25) / 25.0, mode="same")
wind = (win2 - win1) * 0.16 * (0.6 + 0.4 * np.sin(2 * math.pi * 0.17 * t))
# Swell wind slightly during snowstorm (9.5s - 13s)
storm_env = np.exp(-0.5 * ((t - 10.5) / 2.2) ** 2)
wind *= (1.0 + 1.3 * storm_env)
stereo[:, 0] += wind * 0.9
stereo[:, 1] += np.roll(wind, 450) * 0.9

# 2. Felt piano / music-box notes (warm harmonics + soft hammer envelope)
def synth_piano_note(freq, dur=2.6, amp=0.18, pan=0.0):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-tt / 0.012)) * np.exp(-tt / (dur * 0.36))
    sig = (
        1.00 * np.sin(2 * math.pi * freq * tt)
        + 0.32 * np.sin(2 * math.pi * freq * 2.0 * tt) * np.exp(-tt * 2.0)
        + 0.10 * np.sin(2 * math.pi * freq * 3.0 * tt) * np.exp(-tt * 4.0)
        + 0.04 * np.sin(2 * math.pi * freq * 4.01 * tt) * np.exp(-tt * 5.0)
    ) * env * amp
    l = sig * math.cos((pan + 1) * math.pi / 4)
    r = sig * math.sin((pan + 1) * math.pi / 4)
    return l, r

# Note frequencies (Hz)
NOTES = {
    "D2": 73.42, "F2": 87.31, "G2": 98.00, "A2": 110.00, "Bb2": 116.54, "C3": 130.81,
    "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "Bb3": 233.08,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00,
    "Bb4": 466.16, "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "A5": 880.00,
}

melody = [
    # Intro (0-3s): sparse winter piano
    (0.10, "D4", 2.4, 0.16, -0.2), (0.60, "A4", 2.2, 0.15, 0.15),
    (1.10, "F5", 2.0, 0.14, 0.25), (1.50, "E5", 2.0, 0.15, -0.1),
    (2.00, "D5", 1.8, 0.16, 0.1),  (2.50, "A4", 1.6, 0.17, -0.2),
    # Wave 1 bloom (3.0-5.0s): Dm9 rich arpeggio
    (3.00, "D3", 3.0, 0.22, -0.3), (3.00, "A4", 2.5, 0.18, 0.2), (3.00, "F5", 2.8, 0.20, 0.3),
    (3.50, "E5", 1.8, 0.16, -0.2), (4.00, "D5", 2.2, 0.18, 0.1), (4.50, "C5", 1.8, 0.16, -0.15),
    # Wave 2 cabin warmth (5.0-7.0s): Bbmaj7 -> F
    (5.00, "Bb2", 3.0, 0.22, -0.25),(5.00, "D5", 2.5, 0.19, 0.25), (5.00, "F5", 2.6, 0.20, 0.1),
    (5.50, "G4", 1.8, 0.15, -0.2), (6.00, "A4", 2.2, 0.18, 0.2), (6.50, "C5", 1.8, 0.16, -0.1),
    # Forest whip & build (7.0-9.5s): C -> A7 -> build
    (7.00, "C3", 2.8, 0.22, -0.2), (7.00, "E5", 2.4, 0.20, 0.25),
    (7.50, "D5", 1.6, 0.17, -0.15),(8.00, "C5", 2.0, 0.19, 0.15),
    (8.50, "D5", 1.6, 0.18, -0.1), (9.00, "E5", 1.4, 0.20, 0.1),
    # Climax (9.5-12.5s): soaring D minor / F major
    (9.50, "D2", 3.8, 0.24, 0.0),  (9.50, "D4", 3.2, 0.20, -0.2), (9.50, "A5", 3.4, 0.20, 0.3),
    (10.25,"F5", 2.4, 0.18, -0.2), (11.00,"E5", 2.6, 0.19, 0.2),  (11.75,"D5", 2.4, 0.18, -0.1),
    # Resolve (12.5-15.0s)
    (12.50,"D3", 3.2, 0.20, -0.15),(12.50,"A4", 3.2, 0.18, 0.15), (12.50,"F5", 3.2, 0.17, 0.0),
    (13.40,"D5", 2.4, 0.14, 0.1),
]
for start, note, dur, amp, pan in melody:
    l, r = synth_piano_note(NOTES[note], dur, amp, pan)
    add_stereo(l, r, start)

# 3. Lush warm string pad (builds after wave 1, swells at climax)
def add_pad(chord_notes, start, dur, peak_amp=0.11):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    attack = np.minimum(1.0, tt / 0.85)
    release = np.minimum(1.0, (dur - tt) / 1.1)
    env = attack * release
    sig_l = np.zeros(n)
    sig_r = np.zeros(n)
    for i, nm in enumerate(chord_notes):
        f = NOTES[nm]
        # Slight detuned voices for lush orchestral width
        v1 = np.sin(2 * math.pi * f * 0.9985 * tt) + 0.25 * np.sin(2 * math.pi * f * 2.0 * tt)
        v2 = np.sin(2 * math.pi * f * 1.0015 * tt) + 0.25 * np.sin(2 * math.pi * f * 2.0 * tt)
        sig_l += v1 * (0.65 if i % 2 == 0 else 0.35)
        sig_r += v2 * (0.35 if i % 2 == 0 else 0.65)
    sig_l *= env * (peak_amp / len(chord_notes))
    sig_r *= env * (peak_amp / len(chord_notes))
    add_stereo(sig_l, sig_r, start)

add_pad(["D3", "A3", "F4"], 3.0, 2.4, 0.13)
add_pad(["Bb2", "F3", "D4", "A4"], 5.0, 2.4, 0.15)
add_pad(["C3", "G3", "E4", "C5"], 7.0, 2.7, 0.17)
add_pad(["D2", "D3", "A3", "F4", "A4", "D5"], 9.5, 3.6, 0.24)
add_pad(["D3", "A3", "D4", "F4"], 12.4, 2.6, 0.14)

# 4. Crisp cinematic drums / taiko impacts + crystalline chimes on beat events
def synth_impact(strength=1.0, is_climax=False):
    dur = 1.6 if is_climax else 1.1
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    # Pitch-dropping sub-boom
    f0 = 135.0 if is_climax else 115.0
    f1 = 38.0
    freq = f1 + (f0 - f1) * np.exp(-tt * 14.0)
    phase = 2 * math.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-tt * (2.6 if is_climax else 3.8)) * 0.55 * strength
    # Crisp transient punch
    punch_noise = rng.standard_normal(n) * np.exp(-tt * 38.0) * 0.28 * strength
    # Shimmering ice chime on big impacts
    chime = (
        np.sin(2 * math.pi * 1174.66 * tt) * 0.12
        + np.sin(2 * math.pi * 1760.0 * tt) * 0.08
    ) * np.exp(-tt * 3.2) * (strength if is_climax or strength >= 0.9 else 0.25 * strength)
    sig = sub + punch_noise + chime
    return sig, sig * 0.98

def synth_riser(dur=0.65, strength=0.6):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    noise = rng.standard_normal(n)
    smooth = np.convolve(noise, np.ones(18) / 18.0, mode="same")
    env = (tt / dur) ** 2.5
    sweep = np.sin(2 * math.pi * (180 + 700 * (tt / dur) ** 2) * tt) * 0.12
    sig = (smooth * 0.35 + sweep) * env * strength
    return sig, sig

for ev in events:
    if ev["type"] == "riser":
        l, r = synth_riser(0.55, ev["strength"])
        add_stereo(l, r, max(0.0, ev["time"] - 0.05))
    elif ev["type"] in ("impact", "climax", "drum", "pulse"):
        l, r = synth_impact(ev["strength"], is_climax=(ev["type"] == "climax"))
        add_stereo(l, r, ev["time"])

# Soft limiter & fade out at 14.5-15.0s
fade_n = int(0.5 * SR)
stereo[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]
peak = np.max(np.abs(stereo))
if peak > 0.92:
    stereo = np.tanh(stereo / peak * 1.15) * 0.90

# Save WAV (16-bit PCM stereo)
wav_path = os.path.join(OUT_DIR, "winter_theme.wav")
pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
with wave.open(wav_path, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

# Also compute per-frame audio energy curve (0..1) so shader & snow react organically to the music!
frame_samples = SR // FPS
energy = []
for f in range(TOTAL_FRAMES):
    seg = stereo[f * frame_samples : (f + 1) * frame_samples]
    rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
    energy.append(rms)
max_e = max(energy) or 1.0
energy_norm = [round(e / max_e, 4) for e in energy]

beat_data = {
    "audio_path": wav_path,
    "fps": FPS,
    "duration": DURATION,
    "total_frames": TOTAL_FRAMES,
    "bpm": 120,
    "events": events,
    "frame_energy": energy_norm,
}
beats_path = os.path.join(OUT_DIR, "beats.json")
with open(beats_path, "w", encoding="utf-8") as f:
    json.dump(beat_data, f, ensure_ascii=False, indent=2)

print("Generated WAV:", wav_path, "bytes:", os.path.getsize(wav_path))
print("Generated beats.json:", beats_path, "events:", len(events))
