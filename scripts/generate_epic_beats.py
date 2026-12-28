"""
High-Energy 134 BPM Cinematic Chinese-Electronic Winter Drum Soundtrack (15.0s, 450 frames @ 30fps)
Designed for maximum rhythmic punch:
  - Crisp punchy 4-on-the-floor / Taiko-Trap drum groove (134 BPM -> 1 beat = 0.4478s = ~13.43 frames)
  - Driving guzheng / pipa winter arpeggio plucks (D minor pentatonic)
  - Massive sub-bass impacts + snare cracks + metallic sword/ice hits on EVERY single color burst!
  - Huge soaring orchestral + brass + taiko climax at 8.4s (Frame 252)
  - Ethereal shimmer swell into the Sun -> Desk Scroll reveal (11.6s, Frame 348)
"""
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
TOTAL_FRAMES = int(DURATION * FPS)  # 450
N = int(SR * DURATION)
t = np.linspace(0.0, DURATION, N, endpoint=False)
rng = np.random.default_rng(13400)

BPM = 134.0
BEAT_SEC = 60.0 / BPM  # 0.44776s (~13.43 frames)

# Exact story-aligned burst beats (snapped to musical grid of 134 BPM!)
def beat_t(b):
    return round(b * BEAT_SEC, 4)

def beat_f(b):
    return int(round(b * BEAT_SEC * FPS))

# Key visual burst events synchronized to massive drum hits:
burst_events = [
    {"beat": 2.5,  "time": beat_t(2.5),  "frame": beat_f(2.5),  "type": "drop_splash", "strength": 1.00, "label": "burst0_ink_splash"},      # ~1.12s (F34): Ink drop hits ice!
    {"beat": 5.5,  "time": beat_t(5.5),  "frame": beat_f(5.5),  "type": "drum_burst",  "strength": 0.90, "label": "burst1_crimson_plum"},    # ~2.46s (F74): Left crimson plum grove ignites
    {"beat": 8.0,  "time": beat_t(8.0),  "frame": beat_f(8.0),  "type": "drum_burst",  "strength": 0.95, "label": "burst2_teal_peak"},       # ~3.58s (F107): Right teal/sapphire mountain ignites
    {"beat": 10.5, "time": beat_t(10.5), "frame": beat_f(10.5), "type": "drum_burst",  "strength": 1.00, "label": "burst3_stone_arch"},      # ~4.70s (F141): Passing through Snow Stone Arch!
    {"beat": 13.0, "time": beat_t(13.0), "frame": beat_f(13.0), "type": "drum_burst",  "strength": 0.95, "label": "burst4_gold_ginkgo"},     # ~5.82s (F175): Golden ginkgo grove & boat ignite
    {"beat": 15.5, "time": beat_t(15.5), "frame": beat_f(15.5), "type": "drum_burst",  "strength": 0.95, "label": "burst5_pink_blossom"},    # ~6.94s (F208): Peach-pink winter blossoms & twin peaks
    {"beat": 18.5, "time": beat_t(18.5), "frame": beat_f(18.5), "type": "climax",      "strength": 1.00, "label": "burst6_valley_climax"},   # ~8.28s (F249): MASSIVE FULL-VALLEY CLIMAX EXPLOSION!
    {"beat": 26.0, "time": beat_t(26.0), "frame": beat_f(26.0), "type": "sun_flash",   "strength": 1.00, "label": "sun_to_desk_reveal"},     # ~11.64s (F349): Blast into sun -> reveal desk scroll!
]

stereo = np.zeros((N, 2), dtype=np.float64)

def add_st(l, r, start_sec):
    idx = int(start_sec * SR)
    end = min(N, idx + len(l))
    if end > idx:
        stereo[idx:end, 0] += l[: end - idx]
        stereo[idx:end, 1] += r[: end - idx]

# 1. Punchy Taiko + 808 Kick drum
def synth_kick(strength=1.0, heavy=False):
    dur = 0.55 if heavy else 0.34
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    f0 = 175.0 if heavy else 145.0
    f1 = 42.0 if heavy else 48.0
    freq = f1 + (f0 - f1) * np.exp(-tt * 28.0)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-tt * (4.2 if heavy else 8.5))
    body = np.tanh(body * 2.2) * 0.65 * strength
    click = rng.standard_normal(n) * np.exp(-tt * 140.0) * 0.35 * strength
    sig = body + click
    return sig, sig

# 2. Sharp snare / wooden clack / rimshot
def synth_snare(strength=0.75):
    dur = 0.22
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    tone = np.sin(2.0 * math.pi * (210.0 * np.exp(-tt * 18.0) + 145.0) * tt) * np.exp(-tt * 22.0) * 0.35
    noise_snap = rng.standard_normal(n) * np.exp(-tt * 26.0) * 0.42
    # High-pass feel via diff
    hp = np.diff(noise_snap, prepend=0.0) * 1.4
    sig = (tone + hp) * strength
    return sig * 0.96, sig * 1.04

# 3. Crisp closed/open hi-hat ticks for relentless rhythmic drive!
def synth_hat(strength=0.28, open_hat=False):
    dur = 0.18 if open_hat else 0.055
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    raw = rng.standard_normal(n)
    hp = np.diff(np.diff(raw, prepend=0.0), prepend=0.0)
    env = np.exp(-tt * (14.0 if open_hat else 65.0))
    sig = hp * env * strength * 0.32
    return sig * 0.85, sig * 1.15

# 4. Guzheng / Pipa metallic-silk pentatonic pluck (D minor pentatonic: D F G A C)
def synth_guzheng(freq, dur=0.75, amp=0.22, pan=0.0):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / (dur * 0.30))
    # Bright plucked string harmonics + subtle pitch bend on attack
    bend = 1.0 + 0.015 * np.exp(-tt * 35.0)
    phase = 2.0 * math.pi * freq * np.cumsum(bend) / SR
    sig = (
        1.00 * np.sin(phase)
        + 0.55 * np.sin(2.0 * phase) * np.exp(-tt * 3.0)
        + 0.30 * np.sin(3.0 * phase) * np.exp(-tt * 6.0)
        + 0.16 * np.sin(5.0 * phase) * np.exp(-tt * 10.0)
    ) * env * amp
    l = sig * math.cos((pan + 1.0) * math.pi / 4.0)
    r = sig * math.sin((pan + 1.0) * math.pi / 4.0)
    return l, r

# 5. Cinematic Drop Impact (Sub boom + crystalline ice-glass splash + metallic shimmer)
def synth_epic_drop(strength=1.0, climax=False):
    dur = 1.8 if climax else 1.0
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    freq = 36.0 + 130.0 * np.exp(-tt * 16.0)
    sub = np.tanh(np.sin(2.0 * math.pi * np.cumsum(freq) / SR) * 2.0) * np.exp(-tt * (2.2 if climax else 4.5)) * 0.60
    crash = np.diff(rng.standard_normal(n), prepend=0.0) * np.exp(-tt * (3.2 if climax else 7.5)) * 0.25
    chime = (
        np.sin(2.0 * math.pi * 1174.66 * tt) * 0.14
        + np.sin(2.0 * math.pi * 1760.0 * tt) * 0.10
        + np.sin(2.0 * math.pi * 2349.32 * tt) * 0.06
    ) * np.exp(-tt * 3.5)
    sig = (sub + crash + chime) * strength
    return sig, sig * 0.97

# 6. Rising tension swoosh into splashes & climax
def synth_riser(dur=0.85, strength=0.65):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    env = (tt / dur) ** 2.6
    n_s = np.convolve(rng.standard_normal(n), np.ones(12) / 12.0, mode="same")
    sweep = np.sin(2.0 * math.pi * (160.0 + 980.0 * (tt / dur) ** 2.2) * tt) * 0.18
    sig = (n_s * 0.42 + sweep) * env * strength
    return sig, sig

# 7. Epic Brass / Saw-String Anthem Pad for Climax (8.28s - 12.0s)
def add_epic_pad(freqs, start, dur, amp=0.22):
    n = int(SR * dur)
    tt = np.linspace(0.0, dur, n, endpoint=False)
    env = np.minimum(1.0, tt / 0.18) * np.minimum(1.0, (dur - tt) / 0.65)
    # Sidechain pump to 134 BPM quarter notes for HUGE rhythmic groove!
    pump = 0.45 + 0.55 * (1.0 - np.exp(-((tt % BEAT_SEC) / 0.08)))
    sl = np.zeros(n)
    sr = np.zeros(n)
    for i, f in enumerate(freqs):
        # Rich harmonic stack (brass/strings)
        v1 = sum((1.0 / k) * np.sin(2.0 * math.pi * f * k * 0.997 * tt) for k in range(1, 6))
        v2 = sum((1.0 / k) * np.sin(2.0 * math.pi * f * k * 1.003 * tt) for k in range(1, 6))
        sl += v1 * (0.62 if i % 2 == 0 else 0.38)
        sr += v2 * (0.38 if i % 2 == 0 else 0.62)
    sl = np.tanh(sl * 0.5) * env * pump * (amp / len(freqs))
    sr = np.tanh(sr * 0.5) * env * pump * (amp / len(freqs))
    add_st(sl, sr, start)

# --- ARRANGE THE 15s HIGH-ENERGY TRACK ---
# Intro water-drop chime + rising tension (0.0s -> 1.12s)
add_st(*synth_guzheng(587.33, 0.9, 0.24, -0.2), 0.05)
add_st(*synth_guzheng(880.00, 0.8, 0.22, 0.2), 0.35)
add_st(*synth_riser(0.75, 0.62), 0.38)

# Driving drum pattern from beat 2.5 (1.12s) to beat 26.0 (11.64s)
total_beats = int(DURATION / BEAT_SEC)
for b in range(2, 26):
    bt = b * BEAT_SEC
    if b >= 3:
        # Heavy kick on every beat, extra syncopation in climax (b >= 18)!
        add_st(*synth_kick(0.92 if b >= 18 else 0.78, heavy=(b % 2 == 0)), bt)
        if b % 2 == 1:
            add_st(*synth_snare(0.82 if b >= 18 else 0.65), bt)
        # Fast 16th-note driving hi-hats!
        for sub in (0.0, 0.25, 0.5, 0.75):
            st = bt + sub * BEAT_SEC
            if st < beat_t(26.0):
                add_st(*synth_hat(0.40 if sub in (0.0, 0.5) else 0.20, open_hat=(sub == 0.5 and b >= 18)), st)
        # Syncopated extra kick before big bars
        if b % 4 == 2:
            add_st(*synth_kick(0.68, heavy=False), bt + 0.75 * BEAT_SEC)

# Fast driving Guzheng pentatonic ostinato (8th notes from beat 2.5 to 26!)
scale = [293.66, 349.23, 392.00, 440.00, 523.25, 587.33, 698.46, 783.99, 880.00]
pattern = [0, 3, 5, 4, 3, 5, 6, 5, 0, 2, 3, 5, 7, 5, 4, 3]
idx_p = 0
cur_b = 2.5
while cur_b < 26.0:
    freq = scale[pattern[idx_p % len(pattern)]]
    if cur_b >= 18.5:
        freq *= 1.0  # crisp high energy
    pan = -0.35 if idx_p % 2 == 0 else 0.35
    add_st(*synth_guzheng(freq, 0.42, 0.20 if cur_b < 18.5 else 0.25, pan), cur_b * BEAT_SEC)
    cur_b += 0.5
    idx_p += 1

# Pre-climax riser into beat 18.5 & into beat 26.0 sun flash
add_st(*synth_riser(0.95, 0.85), beat_t(18.5) - 0.90)
add_st(*synth_riser(0.80, 0.78), beat_t(26.0) - 0.75)

# Big epic burst hits synced to EVERY single visual burst!
for ev in burst_events:
    is_big = ev["type"] in ("drop_splash", "climax", "sun_flash")
    add_st(*synth_epic_drop(ev["strength"], climax=is_big), ev["time"])
    add_st(*synth_kick(1.0, heavy=True), ev["time"])

# Bassline & Climax Anthem Chords
add_epic_pad([73.42, 146.83, 220.00, 349.23], beat_t(2.5), beat_t(8.0) - beat_t(2.5), amp=0.14)
add_epic_pad([116.54, 174.61, 293.66, 440.00], beat_t(8.0), beat_t(13.0) - beat_t(8.0), amp=0.17)
add_epic_pad([130.81, 196.00, 329.63, 523.25], beat_t(13.0), beat_t(18.5) - beat_t(13.0), amp=0.20)
# MASSIVE CLIMAX ANTHEM (18.5 -> 26.0)
add_epic_pad([73.42, 146.83, 220.00, 293.66, 440.00, 587.33], beat_t(18.5), beat_t(26.0) - beat_t(18.5), amp=0.32)

# Ethereal poetic finale for Desk Scroll Reveal (11.64s -> 15.0s)
add_st(*synth_guzheng(587.33, 2.8, 0.25, -0.25), beat_t(26.0) + 0.05)
add_st(*synth_guzheng(440.00, 2.6, 0.22,  0.25), beat_t(26.0) + 0.45)
add_st(*synth_guzheng(349.23, 2.4, 0.20, -0.15), beat_t(26.0) + 0.90)
add_st(*synth_guzheng(293.66, 2.8, 0.24,  0.00), beat_t(26.0) + 1.45)
add_epic_pad([146.83, 220.00, 293.66, 440.00], beat_t(26.0), DURATION - beat_t(26.0), amp=0.15)

# Master punchy limiter + clean end fade
fade_n = int(0.45 * SR)
stereo[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]
peak = np.max(np.abs(stereo))
if peak > 0.01:
    stereo = np.tanh(stereo / peak * 1.45) * 0.93

wav_path = os.path.join(OUT_DIR, "epic_winter_beats.wav")
pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
with wave.open(wav_path, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

# Per-frame beat energy curve for camera shake & blizzard bursts
hop = SR // FPS
energy = [float(np.sqrt(np.mean(stereo[f * hop : (f + 1) * hop] ** 2))) for f in range(TOTAL_FRAMES)]
max_e = max(energy) or 1.0
energy_norm = [round(e / max_e, 4) for e in energy]

beats_json = os.path.join(OUT_DIR, "epic_beats.json")
with open(beats_json, "w", encoding="utf-8") as f:
    json.dump({
        "audio_path": wav_path,
        "fps": FPS,
        "duration": DURATION,
        "total_frames": TOTAL_FRAMES,
        "bpm": BPM,
        "events": burst_events,
        "frame_energy": energy_norm,
    }, f, ensure_ascii=False, indent=2)

print("Generated high-energy 134 BPM WAV:", wav_path)
for ev in burst_events:
    print(f"  Frame {ev['frame']:3d} ({ev['time']:5.2f}s) -> {ev['label']}")
