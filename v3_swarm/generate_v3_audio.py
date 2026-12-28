"""
Ultra-Punchy 142.0 BPM Chinese-Phonk / Taiko-Electronic Winter Soundtrack Generator (v3 Swarm)
Output:
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\audio\\high_impact_142bpm.wav (15.0s, 44.1kHz, 16-bit stereo)
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\audio\\beats_v3.json (450 frames @ 30fps, 10 exact snapped events)

Sound Architecture:
  - 4-bus studio mix (Drums, Gritty 808 Sub-Bass, Pipa/Guzheng/Phonk-Bell Leads, Cinematic FX/Anthem Pads)
  - Explicit kick/burst transient sidechain ducking for massive crest punch & zero low-end mud
  - Thunderous layered Chinese O-Daiko slams + distorted Phonk 808 glides + metallic rim/snare cracks
  - Rapid 16th & 32nd-note metallic Trap hi-hat stutter rolls + aggressive D-minor pentatonic Pipa/Guzheng riffs
  - Pre-climax vacuum breath -> Earth-shaking Full-Valley Climax Drop (F241) -> Blazing Sun Flash Cut (F349)
  - Poetic classical Guzheng + Xiao breath + Temple Bell outro for the Artist's Walnut Desk Scroll Reveal
"""

import json
import math
import os
import wave
import numpy as np

OUT_DIR = r"D:\WXQ77\Blender_Winter_Ink\v3_swarm\audio"
WAV_PATH = os.path.join(OUT_DIR, "high_impact_142bpm.wav")
JSON_PATH = os.path.join(OUT_DIR, "beats_v3.json")
os.makedirs(OUT_DIR, exist_ok=True)

SR = 44100
DURATION = 15.0
FPS = 30
TOTAL_FRAMES = int(round(DURATION * FPS))  # 450
N = int(round(SR * DURATION))              # 661500
BPM = 142.0
BEAT_SEC = 60.0 / BPM                      # 0.4225352113s (~12.676 frames/beat)

rng = np.random.default_rng(14203)


def beat_t(b: float) -> float:
    return round(float(b) * BEAT_SEC, 4)


def beat_f(b: float) -> int:
    return int(round(float(b) * BEAT_SEC * FPS))


# ---------------------------------------------------------------------------
# Exact 10 Visual Story Events Snapped to 142.0 BPM Musical Grid
# ---------------------------------------------------------------------------
BURST_EVENTS = [
    {"beat": 2.5,  "time": beat_t(2.5),  "frame": beat_f(2.5),  "type": "drop_splash", "strength": 1.00, "label": "burst0_splash"},      # F32  (~30)
    {"beat": 5.0,  "time": beat_t(5.0),  "frame": beat_f(5.0),  "type": "drum_burst",  "strength": 0.95, "label": "burst1_plum_L"},      # F63  (~64)
    {"beat": 7.5,  "time": beat_t(7.5),  "frame": beat_f(7.5),  "type": "drum_burst",  "strength": 0.95, "label": "burst2_peak_R"},      # F95  (~94)
    {"beat": 10.0, "time": beat_t(10.0), "frame": beat_f(10.0), "type": "drum_burst",  "strength": 1.00, "label": "burst3_arch"},        # F127 (~124)
    {"beat": 12.0, "time": beat_t(12.0), "frame": beat_f(12.0), "type": "drum_burst",  "strength": 0.95, "label": "burst4_ginkgo_L"},    # F152 (~154)
    {"beat": 14.5, "time": beat_t(14.5), "frame": beat_f(14.5), "type": "drum_burst",  "strength": 0.95, "label": "burst5_pink_R"},      # F184 (~184)
    {"beat": 17.0, "time": beat_t(17.0), "frame": beat_f(17.0), "type": "drum_burst",  "strength": 0.98, "label": "burst6_twin_peaks"},  # F215 (~214)
    {"beat": 19.0, "time": beat_t(19.0), "frame": beat_f(19.0), "type": "climax",      "strength": 1.00, "label": "burst7_climax_all"},  # F241 (~244)
    {"beat": 22.0, "time": beat_t(22.0), "frame": beat_f(22.0), "type": "drum_burst",  "strength": 0.95, "label": "burst8_sun_ridge"},   # F279 (~282)
    {"beat": 27.5, "time": beat_t(27.5), "frame": beat_f(27.5), "type": "sun_flash",   "strength": 1.00, "label": "sun_to_desk_cut"},    # F349 (~348)
]


# ---------------------------------------------------------------------------
# Fast Studio FFT Band-Sculpting & Panning Helpers (Pure NumPy)
# ---------------------------------------------------------------------------
def fft_filter(sig: np.ndarray, low_hz: float = None, high_hz: float = None, roll_hz: float = 24.0) -> np.ndarray:
    """Smooth raised-cosine spectral filter avoiding ringing while keeping tight frequency pockets."""
    n = len(sig)
    if n < 8:
        return sig
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(sig)
    mask = np.ones_like(freqs)
    if low_hz is not None and low_hz > 0.0:
        w = max(8.0, min(roll_hz, low_hz * 0.45))
        x = np.clip((freqs - (low_hz - w * 0.5)) / w, 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(math.pi * x)
    if high_hz is not None and high_hz > 0.0:
        w = max(20.0, roll_hz * 2.5)
        x = np.clip(((high_hz + w * 0.5) - freqs) / w, 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(math.pi * x)
    return np.fft.irfft(spec * mask, n=n)


def pan_stereo(sig: np.ndarray, pan: float = 0.0, haas_ms: float = 0.0):
    """Constant-power stereo panner with optional micro-Haas widening."""
    p = max(-1.0, min(1.0, float(pan)))
    angle = (p + 1.0) * (math.pi * 0.25)
    l = sig * math.cos(angle)
    r = sig * math.sin(angle)
    if haas_ms > 0.0:
        shift = int(round(SR * haas_ms * 0.001))
        if 0 < shift < len(r):
            r_delayed = np.zeros_like(r)
            r_delayed[shift:] = r[:-shift]
            r = r_delayed
    return l, r


# 4 Dedicated Stereo Mix Buses + Sidechain Trigger Buffer
drum_bus = np.zeros((N, 2), dtype=np.float64)
bass_bus = np.zeros((N, 2), dtype=np.float64)
lead_bus = np.zeros((N, 2), dtype=np.float64)
fx_bus = np.zeros((N, 2), dtype=np.float64)
sc_trig = np.zeros(N, dtype=np.float64)


def add_bus(bus: np.ndarray, l: np.ndarray, r: np.ndarray, start_sec: float):
    idx = int(round(start_sec * SR))
    if idx < 0:
        cut = -idx
        if cut >= len(l):
            return
        l = l[cut:]
        r = r[cut:]
        idx = 0
    end = min(N, idx + len(l))
    if end > idx:
        m = end - idx
        bus[idx:end, 0] += l[:m]
        bus[idx:end, 1] += r[:m]


def add_sidechain_pulse(start_sec: float, depth: float = 1.0, release_sec: float = 0.135):
    idx = int(round(start_sec * SR))
    if idx < 0 or idx >= N:
        return
    n = int(SR * release_sec * 3.2)
    tt = np.arange(n, dtype=np.float64) / SR
    att = np.minimum(1.0, tt / 0.0025)
    rel = np.exp(-tt / release_sec)
    pulse = att * rel * depth
    end = min(N, idx + n)
    sc_trig[idx:end] = np.maximum(sc_trig[idx:end], pulse[: end - idx])


# ---------------------------------------------------------------------------
# Instrument Synthesizers (Chinese-Phonk x Thunderous O-Daiko x Trap)
# ---------------------------------------------------------------------------
def synth_taiko_kick(strength: float = 1.0, heavy: bool = False):
    """Layered punchy Phonk kick transient + resonant Chinese O-Daiko barrel slam."""
    dur = 0.44 if heavy else 0.28
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR

    # 1. Sub-punch transient sweep (mono)
    f0 = 225.0 if heavy else 190.0
    f1 = 45.0 if heavy else 50.0
    freq = f1 + (f0 - f1) * np.exp(-tt * 38.0)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    sub_body = np.sin(phase) * np.exp(-tt * (6.2 if heavy else 9.8))
    # Asymmetric tube/tape punch saturation
    sub_body = np.tanh(sub_body * 2.4 + 0.12 * (sub_body ** 2)) * 0.72

    # 2. O-Daiko chest barrel resonance (inharmonic drumhead modes)
    daiko_modes = (
        0.34 * np.sin(2.0 * math.pi * (96.0 + 38.0 * np.exp(-tt * 22.0)) * tt) * np.exp(-tt * 11.0)
        + 0.20 * np.sin(2.0 * math.pi * (152.0 + 45.0 * np.exp(-tt * 28.0)) * tt) * np.exp(-tt * 16.0)
        + 0.11 * np.sin(2.0 * math.pi * 234.0 * tt) * np.exp(-tt * 24.0)
    )
    if not heavy:
        daiko_modes *= 0.55

    # 3. Rawhide leather skin slap + bachi wooden beater transient
    noise_raw = rng.standard_normal(n)
    skin_slap = fft_filter(noise_raw * np.exp(-tt * 85.0), low_hz=650.0, high_hz=3800.0) * (0.44 if heavy else 0.28)
    click = fft_filter(noise_raw * np.exp(-tt * 280.0), low_hz=2200.0, high_hz=7500.0) * 0.42

    mono_low = (sub_body + daiko_modes) * strength
    slap_l, slap_r = pan_stereo((skin_slap + click) * strength, pan=0.0, haas_ms=0.45 if heavy else 0.0)
    return mono_low + slap_l, mono_low + slap_r


def synth_phonk_808(freq_start: float, dur: float, amp: float = 0.52, freq_end: float = None, grit: float = 2.8):
    """Distorted Phonk 808 sub-bass with optional pitch-glide portamento on tail."""
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR
    if freq_end is not None and abs(freq_end - freq_start) > 0.1:
        glide_start = max(0.02, dur * 0.62)
        u = np.clip((tt - glide_start) / max(0.02, dur - glide_start), 0.0, 1.0)
        u_smooth = u * u * (3.0 - 2.0 * u)
        f_curve = freq_start + (freq_end - freq_start) * u_smooth
    else:
        f_curve = np.full(n, freq_start, dtype=np.float64)
    # Initial punch pitch envelope (+1.2 octave 18ms attack snap)
    f_curve = f_curve * (1.0 + 1.15 * np.exp(-tt * 55.0))
    phase = 2.0 * math.pi * np.cumsum(f_curve) / SR

    # Sine + subtle sawtooth upper harmonic before asymmetric distortion
    raw = np.sin(phase) + 0.24 * np.sin(2.0 * phase) + 0.10 * np.cos(3.0 * phase)
    saturated = np.tanh(raw * grit + 0.18 * (raw ** 3))
    # Sculpt: cut <28Hz sub-DC, low-pass at 340Hz so growl stays tight & huge
    sculpted = fft_filter(saturated, low_hz=29.0, high_hz=340.0, roll_hz=18.0)

    env = np.minimum(1.0, tt / 0.004) * np.minimum(1.0, (dur - tt) / 0.018) * np.exp(-tt * 1.15)
    sig = sculpted * env * amp
    return sig, sig


def synth_phonk_snare(strength: float = 0.85, massive: bool = False):
    """Brutal Phonk/Trap snare + metallic rim crack + wide room snap."""
    dur = 0.26 if massive else 0.19
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR

    # Punchy dual-shell fundamental
    f_body = 172.0 + 140.0 * np.exp(-tt * 36.0)
    body = np.sin(2.0 * math.pi * np.cumsum(f_body) / SR) * np.exp(-tt * 23.0) * 0.52

    # Metallic Phonk rim ring
    ring = (
        0.18 * np.sin(2.0 * math.pi * 1145.0 * tt)
        + 0.13 * np.sin(2.0 * math.pi * 1872.0 * tt)
    ) * np.exp(-tt * 48.0)

    # Crisp stereo wire crack
    n_l = fft_filter(rng.standard_normal(n), low_hz=1600.0, high_hz=12500.0)
    n_r = fft_filter(rng.standard_normal(n), low_hz=1600.0, high_hz=12500.0)
    snap_env = np.exp(-tt * (14.5 if massive else 22.0))
    crack_env = np.exp(-tt * 110.0)

    l = (body + ring + n_l * (0.48 * snap_env + 0.35 * crack_env)) * strength
    r = (body + ring + n_r * (0.48 * snap_env + 0.35 * crack_env)) * strength
    return np.tanh(l * 1.45) * 0.85, np.tanh(r * 1.45) * 0.85


def synth_taiko_rim(strength: float = 0.55, pan: float = 0.0):
    """Hardwood Taiko fuchi rim-clack / bamboo clapper for fast syncopated percussion."""
    dur = 0.075
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR
    wood = (
        0.52 * np.sin(2.0 * math.pi * 1380.0 * tt) * np.exp(-tt * 75.0)
        + 0.38 * np.sin(2.0 * math.pi * 2790.0 * tt) * np.exp(-tt * 105.0)
        + 0.24 * np.sin(2.0 * math.pi * 4180.0 * tt) * np.exp(-tt * 145.0)
    )
    snap = fft_filter(rng.standard_normal(n) * np.exp(-tt * 190.0), low_hz=1800.0, high_hz=9000.0) * 0.45
    return pan_stereo((wood + snap) * strength, pan=pan)


def synth_trap_hat(strength: float = 0.35, open_hat: bool = False, pitch_mult: float = 1.0, pan: float = 0.08):
    """True 6-oscillator metallic cluster + crisp high-sheen noise Trap hi-hat."""
    dur = 0.20 if open_hat else 0.048
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR
    ratios = (317.0, 463.0, 659.0, 887.0, 1213.0, 1697.0)
    metal = np.zeros(n, dtype=np.float64)
    for f0 in ratios:
        metal += np.sign(np.sin(2.0 * math.pi * (f0 * pitch_mult) * tt))
    metal /= len(ratios)
    noise_air = rng.standard_normal(n) * 0.85
    bright = fft_filter(metal * 0.55 + noise_air * 0.65, low_hz=6800.0, high_hz=16500.0)
    env = (1.0 - np.exp(-tt / 0.0012)) * np.exp(-tt * (13.0 if open_hat else 68.0))
    return pan_stereo(bright * env * strength, pan=pan)


def synth_phonk_bell(freq: float, dur: float = 0.28, amp: float = 0.24, pan: float = 0.0):
    """Authentic dark Memphis/Drift-Phonk 808 cowbell fused with Bianzhong bronze overtone."""
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR
    # Classic 808 cowbell 1 : 1.504 square-pulse ratio + warm bronze sub-octave weight
    sq1 = np.tanh(3.4 * np.sin(2.0 * math.pi * freq * tt))
    sq2 = np.tanh(3.4 * np.sin(2.0 * math.pi * (freq * 1.504) * tt))
    bronze = 0.30 * np.sin(2.0 * math.pi * (freq * 0.5) * tt) * np.exp(-tt * 14.0)
    raw = 0.52 * sq1 + 0.46 * sq2 + bronze
    env = (1.0 - np.exp(-tt / 0.0015)) * (0.74 * np.exp(-tt * 17.0) + 0.26 * np.exp(-tt * 6.0))
    # Tight Phonk mid-chest bandpass (520 - 3800 Hz) -> gritty, punchy, zero piercing high-end!
    sig = fft_filter(np.tanh(raw * 1.9) * env, low_hz=500.0, high_hz=3850.0) * amp
    return pan_stereo(sig, pan=pan, haas_ms=0.55)


def synth_pipa_guzheng(freq: float, dur: float = 0.40, amp: float = 0.28, pan: float = 0.0, grit: bool = True):
    """Physical Karplus-Strong plucked silk-steel waveguide Pipa/Guzheng with wooden soundboard body."""
    # Exact concert-pitch integer period waveguide resampled cleanly to SR
    m_period = max(40, int(round(SR / freq)))
    sr_int = m_period * freq
    n_int = int(math.ceil(sr_int * dur)) + m_period * 2
    num_blocks = n_int // m_period

    # Excitation: shaped bamboo/fingernail plectrum pluck impulse + crisp string snap
    exc_tt = np.linspace(0.0, 1.0, m_period, endpoint=False)
    pluck_shape = np.sin(math.pi * exc_tt) * (1.0 - 0.45 * exc_tt)
    noise_burst = rng.standard_normal(m_period) * (0.62 if grit else 0.36)
    cur = pluck_shape * 0.85 + noise_burst
    cur -= np.mean(cur)

    buf = np.zeros(num_blocks * m_period, dtype=np.float64)
    # Brighter damping for aggressive Pipa, warmer silk damping for poetic Guzheng
    bright_a = 0.82 if grit else 0.68
    loss = 0.991 if grit else 0.994
    for b_i in range(num_blocks):
        if grit and b_i < 5:
            # Subtle Pipa metallic fret-buzz nonlinearity on early string excursions!
            cur = np.tanh(cur * 1.38) * 0.86
        buf[b_i * m_period : (b_i + 1) * m_period] = cur
        prev_shifted = np.empty_like(cur)
        prev_shifted[0] = cur[-1]
        prev_shifted[1:] = cur[:-1]
        cur = loss * (bright_a * cur + (1.0 - bright_a) * prev_shifted)

    # Resample to exact 44.1 kHz timeline with subtle expressive pitch bend on attack
    n_out = int(SR * dur)
    tt = np.arange(n_out, dtype=np.float64) / SR
    bend_rate = 1.0 + (0.016 if grit else 0.010) * np.exp(-tt * 42.0)
    src_pos = np.cumsum(bend_rate) * (sr_int / SR)
    src_pos = np.clip(src_pos, 0.0, len(buf) - 1.001)
    idx0 = src_pos.astype(np.int64)
    frac = src_pos - idx0
    str_sig = buf[idx0] * (1.0 - frac) + buf[idx0 + 1] * frac

    # Add Pipa/Guzheng hollow paulownia-wood soundboard body resonances (255 Hz & 540 Hz) + fingernail click
    body = (
        0.22 * np.sin(2.0 * math.pi * 255.0 * tt) * np.exp(-tt * 38.0)
        + 0.16 * np.sin(2.0 * math.pi * 540.0 * tt) * np.exp(-tt * 46.0)
    )
    nail = fft_filter(rng.standard_normal(n_out) * np.exp(-tt * 195.0), low_hz=2000.0, high_hz=6800.0) * (0.28 if grit else 0.14)
    env = np.minimum(1.0, tt / 0.0014) * np.minimum(1.0, np.maximum(0.0, dur - tt) / 0.025)
    out = (str_sig + body + nail) * env
    if grit:
        out = np.tanh(out * 1.45) * 0.88
    return pan_stereo(fft_filter(out, low_hz=135.0, high_hz=8200.0) * amp, pan=pan, haas_ms=0.40)


def synth_burst_impact(ev_type: str, strength: float = 1.0, pitch_idx: int = 0):
    """Massive bespoke sound design for each of the 4 visual burst archetypes (+ FM Chinese Tam-Tam Gong!)."""
    is_climax = ev_type == "climax"
    is_splash = ev_type == "drop_splash"
    is_sun = ev_type == "sun_flash"

    dur = 2.2 if (is_climax or is_sun) else (1.40 if is_splash else 0.95)
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR

    # 1. Tectonic Sub-Drop Slam (mono)
    f_sub = 34.0 + (175.0 if is_climax else 140.0) * np.exp(-tt * 20.0)
    sub = np.tanh(np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * 2.5)
    sub = fft_filter(sub, low_hz=28.0, high_hz=210.0) * np.exp(-tt * (2.0 if (is_climax or is_sun) else 4.2)) * 0.68

    # 2. Stereo Cymbal / Chinese Tam-Tam Bronze Gong / Ice-Crystal Shatter
    n_l = rng.standard_normal(n)
    n_r = rng.standard_normal(n)
    if is_splash:
        shatter_l = fft_filter(n_l, low_hz=1800.0, high_hz=14500.0) * np.exp(-tt * 5.8) * 0.34
        shatter_r = fft_filter(n_r, low_hz=1800.0, high_hz=14500.0) * np.exp(-tt * 5.8) * 0.34
        grains = np.zeros(n, dtype=np.float64)
        for g in range(16):
            gt = 0.012 + g * 0.024
            gi = int(gt * SR)
            gn = min(n - gi, int(0.032 * SR))
            if gn > 16:
                gtt = np.arange(gn, dtype=np.float64) / SR
                gf = 1850.0 + (g % 6) * 520.0
                grains[gi : gi + gn] += np.sin(2.0 * math.pi * gf * gtt) * np.exp(-gtt * 95.0) * 0.13
        shatter_l += grains
        shatter_r += np.roll(grains, 18)
    elif is_sun:
        shatter_l = fft_filter(n_l, low_hz=850.0, high_hz=12000.0) * np.exp(-tt * 2.4) * 0.22
        shatter_r = fft_filter(n_r, low_hz=850.0, high_hz=12000.0) * np.exp(-tt * 2.4) * 0.22
    else:
        decay = 2.0 if is_climax else 5.2
        shatter_l = fft_filter(n_l, low_hz=1000.0, high_hz=13500.0) * np.exp(-tt * decay) * (0.36 if is_climax else 0.24)
        shatter_r = fft_filter(n_r, low_hz=1000.0, high_hz=13500.0) * np.exp(-tt * decay) * (0.36 if is_climax else 0.24)

    # 3. Authentic FM Chinese Tam-Tam Bronze Gong & Bianzhong Bell Resonance
    fm_swell = 1.8 * (1.0 - np.exp(-tt * 14.0)) * np.exp(-tt * 1.9)
    gong = (
        0.22 * np.sin(2.0 * math.pi * 146.83 * tt + fm_swell * np.sin(2.0 * math.pi * 207.65 * tt))
        + 0.16 * np.sin(2.0 * math.pi * 220.00 * tt + fm_swell * np.sin(2.0 * math.pi * 311.13 * tt))
    ) * np.exp(-tt * (1.6 if (is_climax or is_sun) else 3.4))

    pent_chimes = (293.66, 349.23, 392.00, 440.00, 523.25, 587.33, 698.46, 880.00, 783.99)
    cf = 587.33 if is_sun else pent_chimes[pitch_idx % len(pent_chimes)]
    chime = (
        0.18 * np.sin(2.0 * math.pi * cf * tt)
        + 0.11 * np.sin(2.0 * math.pi * (cf * 1.5) * tt)
    ) * np.exp(-tt * (1.7 if is_sun else 3.8))

    l = (sub + shatter_l + (gong + chime) * 1.06) * strength
    r = (sub + shatter_r + (gong + chime) * 0.94) * strength
    return l, r


def synth_riser(dur: float, strength: float = 0.75, scream: bool = False):
    """High-tension pitch + stereo filtered noise riser cresting sharply into drops."""
    n = int(SR * dur)
    tt = np.arange(n, dtype=np.float64) / SR
    u = tt / dur
    env = (u ** 2.5) * np.minimum(1.0, (dur - tt) / 0.012)

    # Rising dual-detuned supersaw/suona tension sweep
    f0 = 180.0 if not scream else 240.0
    f1 = 1480.0 if not scream else 2350.0
    freq = f0 + (f1 - f0) * (u ** 2.2)
    ph1 = 2.0 * math.pi * np.cumsum(freq * 0.994) / SR
    ph2 = 2.0 * math.pi * np.cumsum(freq * 1.006) / SR
    sweep_l = np.tanh((np.sin(ph1) + 0.5 * np.sin(2.0 * ph1)) * 1.5) * 0.24
    sweep_r = np.tanh((np.sin(ph2) + 0.5 * np.sin(2.0 * ph2)) * 1.5) * 0.24

    # Rising whoosh noise
    nl = fft_filter(rng.standard_normal(n), low_hz=450.0, high_hz=12000.0) * 0.36
    nr = fft_filter(rng.standard_normal(n), low_hz=450.0, high_hz=12000.0) * 0.36
    # Fast 16th-note chopper gate in final 40% of riser for adrenaline!
    chop = 1.0 - 0.35 * (u > 0.55) * (0.5 - 0.5 * np.cos(2.0 * math.pi * (4.0 / BEAT_SEC) * tt))
    return (sweep_l + nl) * env * chop * strength, (sweep_r + nr) * env * chop * strength


def add_anthem_chord(freqs, start_sec: float, dur: float, amp: float = 0.28, airy_xiao: bool = False):
    """Wide stereo orchestral brass/strings (or airy Xiao-flute harmonics for Desk outro)."""
    n = int(SR * dur)
    if n <= 32:
        return
    tt = np.arange(n, dtype=np.float64) / SR
    att = 0.32 if airy_xiao else 0.045
    rel = 0.75 if airy_xiao else 0.18
    env = np.minimum(1.0, tt / att) * np.minimum(1.0, np.maximum(0.0, dur - tt) / rel)

    sl = np.zeros(n, dtype=np.float64)
    sr = np.zeros(n, dtype=np.float64)
    max_h = 3 if airy_xiao else 7
    for i, f in enumerate(freqs):
        vib = 1.0 + (0.0035 if airy_xiao else 0.0018) * np.sin(2.0 * math.pi * 5.2 * tt + i)
        ph_l = 2.0 * math.pi * f * 0.9965 * np.cumsum(vib) / SR
        ph_r = 2.0 * math.pi * f * 1.0035 * np.cumsum(vib) / SR
        vl = sum((1.0 / (k ** (1.4 if airy_xiao else 0.95))) * np.sin(k * ph_l) for k in range(1, max_h + 1))
        vr = sum((1.0 / (k ** (1.4 if airy_xiao else 0.95))) * np.sin(k * ph_r) for k in range(1, max_h + 1))
        w_l = 0.66 if i % 2 == 0 else 0.34
        sl += vl * w_l
        sr += vr * (1.0 - w_l)

    if airy_xiao:
        # Gentle bamboo breath air harmonic
        breath = fft_filter(rng.standard_normal(n), low_hz=1200.0, high_hz=5500.0) * 0.08
        sl = fft_filter(sl, low_hz=130.0, high_hz=3600.0) + breath
        sr = fft_filter(sr, low_hz=130.0, high_hz=3600.0) - breath
    else:
        sl = fft_filter(np.tanh(sl * 0.65), low_hz=135.0, high_hz=6800.0)
        sr = fft_filter(np.tanh(sr * 0.65), low_hz=135.0, high_hz=6800.0)

    gain = amp / max(1, len(freqs) ** 0.65)
    add_bus(fx_bus, sl * env * gain, sr * env * gain, start_sec)


# ===========================================================================
# FULL 15.0s (35.5 BEATS @ 142 BPM) ARRANGEMENT
# ===========================================================================

# 1. INTRO (0.00s -> 1.056s, Beats 0.0 -> 2.5): Falling glowing ink droplet above frozen canyon!
add_bus(lead_bus, *synth_pipa_guzheng(587.33, 0.75, 0.30, pan=-0.25, grit=False), 0.03)   # D5 icy pluck
add_bus(lead_bus, *synth_pipa_guzheng(880.00, 0.65, 0.28, pan=0.28, grit=False), beat_t(0.75))  # A5 harmonic
add_bus(lead_bus, *synth_pipa_guzheng(1174.66, 0.55, 0.26, pan=-0.12, grit=False), beat_t(1.50))  # D6 droplet ping
add_bus(fx_bus, *synth_riser(beat_t(2.5) - 0.14, strength=0.78, scream=False), 0.14)

# Pre-drop Taiko rim triplet pickup right into Beat 2.5 splash!
for k, sb in enumerate((1.75, 2.0, 2.25)):
    add_bus(drum_bus, *synth_taiko_rim(0.45 + 0.15 * k, pan=-0.3 + 0.3 * k), beat_t(sb))

# 2. RELENTLESS 142 BPM CHINESE-PHONK / TAIKO DRUM & TRAP HI-HAT ENGINE (Beats 2.5 -> 27.5)
# Note: Pre-climax vacuum breath mute in [18.72 .. 19.00) so Beat 19.0 Climax Drop detonates!
VACUUM_START = beat_t(18.72)
VACUUM_END = beat_t(19.0)
CUT_TIME = beat_t(27.5)  # 11.6197s (Frame 349)

for b in range(3, 28):
    bt = beat_t(b)
    if VACUUM_START <= bt < VACUUM_END or bt >= CUT_TIME - 0.01:
        continue

    in_sprint = b >= 12
    in_climax = b >= 19

    # Driving 4-on-the-floor / Phonk kick + O-Daiko slam on every beat (except beat 18 which builds snare roll)
    if b != 18:
        k_str = 0.98 if in_climax else (0.88 if in_sprint else 0.82)
        add_bus(drum_bus, *synth_taiko_kick(k_str, heavy=(b % 2 == 0 or in_climax)), bt)
        add_sidechain_pulse(bt, depth=1.0 if in_climax else 0.85, release_sec=0.13)

    # Syncopated Phonk extra kick pushes (".75" & ".5" off-beats)
    if b in (4, 6, 8, 11, 13, 15, 20, 21, 23, 25):
        kt2 = beat_t(b + 0.5 if b in (6, 13, 21, 25) else b + 0.75)
        if kt2 < VACUUM_START or kt2 >= VACUUM_END:
            if kt2 < CUT_TIME - 0.04:
                add_bus(drum_bus, *synth_taiko_kick(0.76, heavy=False), kt2)
                add_sidechain_pulse(kt2, depth=0.65, release_sec=0.10)

    # Brutal Phonk Snare / Clap crack on backbeats (odd beats 3, 5, 7... + double-time energy in climax!)
    if b % 2 == 1 and b != 19:
        add_bus(drum_bus, *synth_phonk_snare(0.94 if in_climax else 0.82, massive=in_climax), bt)
    elif in_climax and b in (20, 22, 24, 26):
        # Off-beat Ghost/Rim-Snare syncopation in climax
        add_bus(drum_bus, *synth_taiko_rim(0.68, pan=0.25), beat_t(b + 0.5))

    # Syncopated Taiko hardwood rim-clacks (16th-note Chinese percussion groove)
    for r_sub, r_pan in ((0.25, -0.42), (0.75, 0.42)):
        if (b + int(r_sub * 4)) % 2 == 0 and b != 18:
            rt = beat_t(b + r_sub)
            if (rt < VACUUM_START or rt >= VACUUM_END) and rt < CUT_TIME - 0.02:
                add_bus(drum_bus, *synth_taiko_rim(0.46 if not in_climax else 0.56, pan=r_pan), rt)

    # Rapid 16th-note Trap Hi-Hats + Signature 32nd-note pitched stutter rolls before drops/bars!
    do_stutter_roll = b in (4, 7, 9, 11, 14, 16, 21, 23, 26)
    if do_stutter_roll:
        # First half of beat: two 16ths; second half: blazing four 32nd-note pitch-descending trap roll!
        for sub in (0.0, 0.25):
            ht = beat_t(b + sub)
            add_bus(drum_bus, *synth_trap_hat(0.40 if sub == 0.0 else 0.26, open_hat=False, pan=-0.15), ht)
        for r_i in range(4):
            ht = beat_t(b + 0.5 + r_i * 0.125)
            if (ht < VACUUM_START or ht >= VACUUM_END) and ht < CUT_TIME - 0.02:
                pm = 1.12 - 0.07 * r_i
                p_pan = -0.35 + 0.23 * r_i
                add_bus(drum_bus, *synth_trap_hat(0.32 + 0.06 * r_i, open_hat=False, pitch_mult=pm, pan=p_pan), ht)
    elif b != 18:
        for sub in (0.0, 0.25, 0.5, 0.75):
            ht = beat_t(b + sub)
            if (ht < VACUUM_START or ht >= VACUUM_END) and ht < CUT_TIME - 0.02:
                is_open = (sub == 0.5) and (b % 2 == 0 or in_climax)
                vel = 0.44 if sub in (0.0, 0.5) else 0.25
                add_bus(drum_bus, *synth_trap_hat(vel, open_hat=is_open, pan=0.18 if sub >= 0.5 else -0.18), ht)

# Blistering Pre-Climax Acceleration Fill (Beats 17.0 -> 18.72) -> Vacuum Silence -> CLIMAX!
fill_steps = (17.25, 17.5, 17.75, 18.0, 18.125, 18.25, 18.375, 18.5, 18.58, 18.66)
for idx_f, fb in enumerate(fill_steps):
    u_f = idx_f / max(1, len(fill_steps) - 1)
    ft = beat_t(fb)
    add_bus(drum_bus, *synth_phonk_snare(0.48 + 0.50 * u_f, massive=(u_f > 0.7)), ft)
    add_bus(drum_bus, *synth_taiko_kick(0.50 + 0.42 * u_f, heavy=(idx_f % 2 == 0)), ft)
    add_bus(drum_bus, *synth_taiko_rim(0.45 + 0.35 * u_f, pan=-0.5 + u_f), ft)

# 3. GRITTY DISTORTED PHONK 808 SUB-BASSLINE WITH PORTAMENTO GLIDES (Beats 2.5 -> 27.5)
# D1=36.71Hz, F1=43.65Hz, G1=49.00Hz, Ab1=51.91Hz (Phonk dark tension!), A1=55.00Hz, Bb1=58.27Hz, D2=73.42Hz
bass_phrases = [
    # (start_beat, dur_beats, f_start, f_end, amp)
    (2.5,  2.4, 36.71, 36.71, 0.54),   # Splash D1 rumble
    (5.0,  2.4, 36.71, 43.65, 0.54),   # Plum L -> glide to F1
    (7.5,  2.4, 43.65, 49.00, 0.55),   # Peak R -> glide to G1
    (10.0, 1.9, 55.00, 36.71, 0.58),   # Stone Arch A1 -> octave-drop dive to D1!
    (12.0, 2.4, 36.71, 58.27, 0.56),   # Ginkgo L D1 -> glide to Bb1
    (14.5, 2.4, 49.00, 55.00, 0.56),   # Pink R G1 -> glide to A1
    (17.0, 1.7, 55.00, 73.42, 0.58),   # Twin Peaks A1 -> high D2 tension slide (stops at 18.70 for vacuum!)
    # EARTH-SHAKING CLIMAX 808 PHONK RIFF (Beats 19.0 -> 27.5)
    (19.0, 1.45, 36.71, 36.71, 0.64),
    (20.5, 1.45, 36.71, 73.42, 0.62),  # Octave D2 Phonk jump!
    (22.0, 1.45, 43.65, 43.65, 0.64),  # Sun Ridge F1
    (23.5, 1.45, 49.00, 51.91, 0.62),  # Phonk Ab1 grit slide
    (25.0, 1.20, 55.00, 55.00, 0.62),
    (26.25, 1.20, 58.27, 73.42, 0.64), # Final soaring sub climb into Sun Flash!
]
for sb, db, f_a, f_b, b_amp in bass_phrases:
    add_bus(
        bass_bus,
        *synth_phonk_808(f_a, db * BEAT_SEC, amp=b_amp, freq_end=f_b, grit=3.1 if sb >= 19.0 else 2.6),
        beat_t(sb),
    )

# 4. AGGRESSIVE FAST 16TH-NOTE PIPA/GUZHENG PENTATONIC RIFFS + DRIFT-PHONK BRONZE COWBELL HOOK
# D minor pentatonic + Ab blues/phonk passing tone across 2.5 octaves
SCALE = [
    293.66,  # 0: D4
    349.23,  # 1: F4
    392.00,  # 2: G4
    415.30,  # 3: Ab4 (Phonk dark inflection)
    440.00,  # 4: A4
    523.25,  # 5: C5
    587.33,  # 6: D5
    698.46,  # 7: F5
    783.99,  # 8: G5
    830.61,  # 9: Ab5
    880.00,  # 10: A5
    1046.50, # 11: C6
    1174.66, # 12: D6
]

# Fast driving 16th-note (0.25 beat = ~105ms) Pipa/Guzheng sword-dance riff in chest-punching D4..A5 register!
RIFF_ACT1 = [0, 4, 6, 4,  7, 6, 4, 2,  0, 2, 4, 6,  7, 6, 4, 1]
RIFF_ACT2 = [4, 6, 7, 8,  9, 8, 7, 6,  4, 6, 8, 10, 8, 7, 6, 4]
RIFF_CLIMAX = [6, 10, 8, 9, 8, 7, 6, 4,  6, 7, 8, 10, 11, 10, 8, 6]

step_idx = 0
cur_b = 2.5
while cur_b < 27.5 - 1e-6:
    nt = beat_t(cur_b)
    if not (VACUUM_START - 0.02 <= nt < VACUUM_END):
        if cur_b < 12.0:
            # Play crisp 8th notes with 16th-note bursts on every 2nd beat for bouncy momentum
            play = (step_idx % 2 == 0) or (step_idx % 8 in (5, 7))
            note_idx = RIFF_ACT1[step_idx % len(RIFF_ACT1)]
            p_amp = 0.27
        elif cur_b < 19.0:
            # Full relentless 16th-note Pipa sprint!
            play = True
            note_idx = RIFF_ACT2[step_idx % len(RIFF_ACT2)]
            p_amp = 0.30
        else:
            # Blazing Climax Pipa/Guzheng + low-D3/D4 power string!
            play = True
            note_idx = RIFF_CLIMAX[step_idx % len(RIFF_CLIMAX)]
            p_amp = 0.32

        if play:
            freq = SCALE[note_idx]
            pan = 0.42 * math.sin(step_idx * 1.15)
            dur_n = 0.26 if cur_b >= 12.0 else 0.36
            add_bus(lead_bus, *synth_pipa_guzheng(freq, dur_n, p_amp, pan=pan, grit=True), nt)
            if cur_b >= 19.0 and step_idx % 2 == 0:
                # Double an octave below on alternating 8th notes for massive acoustic string body weight
                add_bus(lead_bus, *synth_pipa_guzheng(max(146.83, freq * 0.5), 0.32, 0.23, pan=-pan, grit=True), nt)
    cur_b += 0.25
    step_idx += 1

# Signature Drift-Phonk Bronze Cowbell / Bianzhong Hook (dark D5-A5 Memphis/Phonk register: 587-880Hz!)
phonk_bell_notes = [
    # Act II Stone Arch -> Twin Peaks hook (syncopated Phonk rhythm)
    (10.0,  587.33, 0.21), (10.75, 587.33, 0.19), (11.5,  698.46, 0.21),
    (12.0,  587.33, 0.23), (12.75, 698.46, 0.21), (13.5,  783.99, 0.22), (14.0, 698.46, 0.20),
    (14.5,  587.33, 0.23), (15.25, 523.25, 0.20), (16.0,  587.33, 0.22), (16.5, 698.46, 0.23),
    (17.0,  783.99, 0.25), (17.5,  830.61, 0.25), (18.0,  880.00, 0.26), (18.375, 880.00, 0.27),
    # Act III FULL CLIMAX DRIFT-PHONK ANTHEM HOOK (Beats 19.0 -> 27.0)
    (19.0,  587.33, 0.29), (19.5,  587.33, 0.26), (20.0,  698.46, 0.28), (20.5,  783.99, 0.29),
    (21.0,  830.61, 0.30), (21.5,  783.99, 0.27), (22.0,  587.33, 0.30), (22.75, 698.46, 0.27),
    (23.5,  783.99, 0.29), (24.0,  880.00, 0.30), (24.5,  783.99, 0.28), (25.0,  698.46, 0.28),
    (25.5,  783.99, 0.29), (26.0,  880.00, 0.31), (26.5,  880.00, 0.31), (27.0, 1046.50, 0.32),
]
for idx_b, (bb, bf, ba) in enumerate(phonk_bell_notes):
    b_pan = -0.22 if idx_b % 2 == 0 else 0.22
    add_bus(lead_bus, *synth_phonk_bell(bf, dur=0.26, amp=ba, pan=b_pan), beat_t(bb))

# 5. DRAMATIC RISERS & ALL 10 EXACT STORY BURST IMPACTS
# Mini swoosh risers into key bursts + screaming pre-climax & sun-blast risers!
add_bus(fx_bus, *synth_riser(0.55, strength=0.52, scream=False), beat_t(10.0) - 0.55)  # Into Stone Arch
add_bus(fx_bus, *synth_riser(beat_t(18.74) - beat_t(17.0), strength=0.92, scream=True), beat_t(17.0))  # Into Climax vacuum!
add_bus(fx_bus, *synth_riser(beat_t(27.5) - beat_t(24.2), strength=0.88, scream=True), beat_t(24.2))   # Rocket into Blazing Sun!

for idx_ev, ev in enumerate(BURST_EVENTS):
    et = ev["time"]
    etype = ev["type"]
    estr = ev["strength"]
    add_bus(fx_bus, *synth_burst_impact(etype, strength=estr, pitch_idx=idx_ev), et)
    # Reinforce every single burst with a heavy O-Daiko + sidechain punch!
    add_bus(drum_bus, *synth_taiko_kick(strength=1.05 * estr, heavy=True), et)
    if etype in ("drum_burst", "climax"):
        add_bus(drum_bus, *synth_phonk_snare(strength=0.90 * estr, massive=(etype == "climax")), et)
    add_sidechain_pulse(et, depth=1.0, release_sec=0.16 if etype in ("climax", "drop_splash", "sun_flash") else 0.13)

# Enforce razor-sharp Pre-Climax Vacuum Breath (beat 18.76 -> 18.995) across buses for maximum drop contrast!
vac_i0 = int(round(beat_t(18.76) * SR))
vac_i1 = int(round((beat_t(19.0) - 0.003) * SR))
if vac_i1 > vac_i0:
    vac_len = vac_i1 - vac_i0
    fade_into_vac = np.linspace(1.0, 0.04, min(vac_len, int(0.025 * SR)))
    for bus in (drum_bus, bass_bus, lead_bus, fx_bus):
        bus[vac_i0 : vac_i0 + len(fade_into_vac), :] *= fade_into_vac[:, None]
        if vac_i0 + len(fade_into_vac) < vac_i1:
            bus[vac_i0 + len(fade_into_vac) : vac_i1, :] *= 0.04

# 6. SIDECHAINED CINEMATIC HARMONIC PADS & EARTH-SHAKING CLIMAX ANTHEM
add_anthem_chord([146.83, 220.00, 293.66, 349.23], beat_t(2.5), beat_t(10.0) - beat_t(2.5), amp=0.18)
add_anthem_chord([174.61, 261.63, 349.23, 440.00], beat_t(10.0), beat_t(14.5) - beat_t(10.0), amp=0.22)
add_anthem_chord([196.00, 293.66, 392.00, 523.25], beat_t(14.5), beat_t(18.75) - beat_t(14.5), amp=0.25)
# MASSIVE CLIMAX BRASS/STRINGS WALL (Beats 19.0 -> 27.5)
add_anthem_chord([146.83, 220.00, 293.66, 440.00, 587.33, 698.46], beat_t(19.0), beat_t(22.0) - beat_t(19.0), amp=0.38)
add_anthem_chord([174.61, 261.63, 349.23, 523.25, 698.46, 880.00], beat_t(22.0), beat_t(25.0) - beat_t(22.0), amp=0.40)
add_anthem_chord([196.00, 293.66, 440.00, 587.33, 880.00, 1174.66], beat_t(25.0), beat_t(27.5) - beat_t(25.0), amp=0.44)

# Cleanly mute aggressive canyon distortion buses right after sun_to_desk_cut (F349 = 11.6197s)
cut_idx = int(round(CUT_TIME * SR))
tail_fade = int(0.06 * SR)
if cut_idx + tail_fade < N:
    cf_curve = np.linspace(1.0, 0.0, tail_fade)[:, None]
    bass_bus[cut_idx : cut_idx + tail_fade, :] *= cf_curve
    bass_bus[cut_idx + tail_fade :, :] = 0.0
    lead_bus[cut_idx : cut_idx + tail_fade, :] *= cf_curve
    lead_bus[cut_idx + tail_fade :, :] = 0.0

# 7. ACT IV — POETIC ARTIST'S WALNUT DESK SCROLL REVEAL OUTRO (11.62s -> 15.00s, Frames 349..450)
# Expressive classical Guzheng cascade + airy Xiao bamboo-flute chord + gentle deep heartbeat Taiko
desk_plucks = [
    (0.04, 1174.66, 2.2, 0.26, -0.32),  # High D6 sunlight sparkle
    (0.28, 880.00,  2.3, 0.25,  0.30),  # A5
    (0.56, 698.46,  2.3, 0.24, -0.24),  # F5
    (0.88, 587.33,  2.4, 0.26,  0.22),  # D5
    (1.26, 440.00,  2.2, 0.24, -0.18),  # A4
    (1.68, 349.23,  2.1, 0.23,  0.16),  # F4
    (2.12, 293.66,  2.3, 0.28,  0.00),  # Warm settled D4 tonic resolution on scroll!
]
for dt_off, df, ddur, damp, dpan in desk_plucks:
    add_bus(lead_bus, *synth_pipa_guzheng(df, ddur, damp, pan=dpan, grit=False), CUT_TIME + dt_off)

add_anthem_chord([146.83, 220.00, 293.66, 440.00, 587.33], CUT_TIME + 0.05, DURATION - CUT_TIME - 0.05, amp=0.24, airy_xiao=True)
# Two warm, majestic distant heartbeat O-Daiko pulses on Beat 30.0 & Beat 32.0
add_bus(drum_bus, *synth_taiko_kick(0.48, heavy=True), beat_t(30.0))
add_bus(drum_bus, *synth_taiko_kick(0.36, heavy=True), beat_t(32.0))


# ===========================================================================
# STUDIO BUS MIXING, SIDECHAIN DUCKING & LOOKAHEAD MASTERING LIMITER
# ===========================================================================
duck_bass = 1.0 - 0.42 * sc_trig[:, None]
duck_lead = 1.0 - 0.34 * sc_trig[:, None]
duck_fx = 1.0 - 0.62 * sc_trig[:, None]

# Subtle bus glue saturation preserving transient punch
drum_glued = np.tanh(drum_bus * 1.18) * 0.96
stereo = drum_glued + bass_bus * duck_bass + lead_bus * duck_lead + fx_bus * duck_fx

# Remove any sub-26Hz DC/rumble across both stereo channels so 100% of headroom goes to audible punch
for ch in range(2):
    stereo[:, ch] = fft_filter(stereo[:, ch], low_hz=26.0, high_hz=18500.0, roll_hz=14.0)

# Clean musical fade-in (3ms click-free start) & smooth final fade-out (last 0.42s -> exact 0.0)
fi_n = int(0.003 * SR)
stereo[:fi_n, :] *= np.linspace(0.0, 1.0, fi_n)[:, None]
fo_n = int(0.42 * SR)
stereo[-fo_n:, :] *= (np.linspace(1.0, 0.0, fo_n) ** 1.5)[:, None]

# Normalize via active-canyon 99.2th percentile + 12ms-attack punch compressor + analog tape ceiling
canyon_i0 = int(beat_t(2.5) * SR)
canyon_i1 = int(CUT_TIME * SR)
p992 = float(np.percentile(np.abs(stereo[canyon_i0:canyon_i1]), 99.2))
if p992 > 1e-6:
    stereo *= 0.98 / p992

# Fast-transient-preserving bus compressor (12ms attack lets drum cracks punch right through!)
inst_env = np.max(np.abs(stereo), axis=1)
att_c = math.exp(-1.0 / (0.012 * SR))
rel_c = math.exp(-1.0 / (0.085 * SR))
comp_gain = np.ones(N, dtype=np.float64)
env_state = 0.0
THRESH = 0.58
RATIO_SLOPE = 0.52  # ~2.1:1 glue ratio above threshold
for i in range(N):
    x_abs = inst_env[i]
    if x_abs > env_state:
        env_state = att_c * env_state + (1.0 - att_c) * x_abs
    else:
        env_state = rel_c * env_state + (1.0 - rel_c) * x_abs
    if env_state > THRESH:
        over_db = 20.0 * math.log10(env_state / THRESH)
        gr_db = -over_db * RATIO_SLOPE
        comp_gain[i] = 10.0 ** (gr_db / 20.0)

stereo *= (comp_gain * 1.24)[:, None]

# Warm Soft-Knee Analog Tape Saturator & True Brickwall Ceiling at 0.955 (-0.40 dBFS) -> ZERO clipping!
CEILING = 0.955
stereo = CEILING * np.tanh(stereo / CEILING)

# Re-affirm clean exact fade-out tail
stereo[-fo_n:, :] *= np.linspace(1.0, 0.0, fo_n)[:, None]

# Write 44.1kHz 16-bit Stereo PCM WAV
pcm = np.round(stereo * 32767.0).astype(np.int16)
with wave.open(WAV_PATH, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

# Compute Frame-Exact Normalized Energy Table (450 floats in 0..1)
hop = SR // FPS  # 1470 samples/frame
raw_energy = [
    float(np.sqrt(np.mean(stereo[f * hop : (f + 1) * hop] ** 2)))
    for f in range(TOTAL_FRAMES)
]
max_e = max(raw_energy) if max(raw_energy) > 0.0 else 1.0
frame_energy = [round(min(1.0, max(0.0, e / max_e)), 4) for e in raw_energy]

beats_payload = {
    "audio_path": WAV_PATH,
    "fps": FPS,
    "duration": DURATION,
    "total_frames": TOTAL_FRAMES,
    "bpm": BPM,
    "events": BURST_EVENTS,
    "frame_energy": frame_energy,
}

with open(JSON_PATH, "w", encoding="utf-8") as jf:
    json.dump(beats_payload, jf, ensure_ascii=False, indent=2)


# ===========================================================================
# BUILT-IN QA & CONTRACT VERIFICATION
# ===========================================================================
clipped_samples = int(np.sum(np.abs(pcm) >= 32767))
overall_rms = float(np.sqrt(np.mean(stereo ** 2)))
canyon_i0 = int(beat_t(2.5) * SR)
canyon_i1 = int(CUT_TIME * SR)
canyon_rms = float(np.sqrt(np.mean(stereo[canyon_i0:canyon_i1] ** 2)))
peak_val = float(np.max(np.abs(stereo)))
peak_dbfs = 20.0 * math.log10(max(1e-9, peak_val))
overall_rms_dbfs = 20.0 * math.log10(max(1e-9, overall_rms))
canyon_rms_dbfs = 20.0 * math.log10(max(1e-9, canyon_rms))

expected_labels = [
    "burst0_splash",
    "burst1_plum_L",
    "burst2_peak_R",
    "burst3_arch",
    "burst4_ginkgo_L",
    "burst5_pink_R",
    "burst6_twin_peaks",
    "burst7_climax_all",
    "burst8_sun_ridge",
    "sun_to_desk_cut",
]
actual_labels = [e["label"] for e in beats_payload["events"]]
assert actual_labels == expected_labels, f"Label mismatch: {actual_labels}"
assert len(frame_energy) == 450, f"Expected 450 frame_energy values, got {len(frame_energy)}"
assert clipped_samples == 0, f"Found {clipped_samples} clipped samples!"
assert pcm.shape == (661500, 2), f"Unexpected PCM shape: {pcm.shape}"

print("=== V3 142 BPM CHINESE-PHONK / TAIKO AUDIO QA ===")
print(f"WAV Path        : {WAV_PATH} ({os.path.getsize(WAV_PATH):,} bytes)")
print(f"JSON Path       : {JSON_PATH}")
print(f"Sample Rate/Len : {SR} Hz, {DURATION:.1f}s ({N} stereo samples, {TOTAL_FRAMES} frames @ {FPS}fps)")
print(f"True Peak       : {peak_val:.4f} ({peak_dbfs:.2f} dBFS) | Clipped samples: {clipped_samples}")
print(f"Overall RMS     : {overall_rms:.4f} ({overall_rms_dbfs:.2f} dBFS)")
print(f"Canyon Act RMS  : {canyon_rms:.4f} ({canyon_rms_dbfs:.2f} dBFS) -> HIGH-IMPACT PUNCH!")
print("--- 10 Snapped 142 BPM Events ---")
for ev in BURST_EVENTS:
    fe = frame_energy[min(TOTAL_FRAMES - 1, ev["frame"])]
    print(f"  {ev['label']:18s} | beat={ev['beat']:4.1f} | time={ev['time']:6.4f}s | frame={ev['frame']:3d} | type={ev['type']:11s} | str={ev['strength']:.2f} | E={fe:.3f}")
