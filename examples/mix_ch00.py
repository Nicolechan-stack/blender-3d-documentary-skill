"""
mix_ch00.py — Data-Driven, Peak-Aligned 4-Stem Sound Mixer (48 kHz, numpy + ffmpeg)
for ch00_cold_open (The Empty Wall, Paris 1911).
Implements:
  - put(stem, sound, time, gain, fades, align='peak')
  - Voice-driven sidechain ducking (music -7 dB, beds -5 dB, 80ms attack / 400ms release)
  - Separate stem export + final -14 LUFS / -1 dBTP master pass via ffmpeg
"""

import os
import json
import subprocess
import numpy as np

SR = 48000
PROJ = os.environ.get("DOC_PROJECT_DIR", os.getcwd())
AUD = os.path.join(PROJ, "03_audio", "ch00_cold_open")


def db_to_lin(db):
    return 10.0 ** (db / 20.0)


def read_wav_mono(path):
    tmp = path + ".48k.f32"
    subprocess.run(
        ["ffmpeg", "-y", "-i", path, "-ar", str(SR), "-ac", "1", "-f", "f32le", tmp],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
    )
    data = np.fromfile(tmp, dtype=np.float32)
    os.remove(tmp)
    return data


def write_wav_stereo(path, stereo):
    stereo = np.clip(stereo, -0.99, 0.99).astype(np.float32)
    raw = path + ".f32"
    stereo.tofile(raw)
    subprocess.run(
        ["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw, "-c:a", "pcm_s24le", path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
    )
    os.remove(raw)


def lowpass_1pole(x, cutoff_hz):
    rc = 1.0 / (2.0 * np.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    out = np.empty_like(x)
    y = 0.0
    for i in range(len(x)):
        y += a * (x[i] - y)
        out[i] = y
    return out


def make_envelope(n, attack_s=0.05, release_s=0.2):
    env = np.ones(n, dtype=np.float32)
    na = min(n, int(attack_s * SR))
    nr = min(n, int(release_s * SR))
    if na > 0:
        env[:na] = np.linspace(0.0, 1.0, na, dtype=np.float32)
    if nr > 0:
        env[-nr:] *= np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return env


def put(stem, sound, event_time, gain_db=0.0, fade_in=0.01, fade_out=0.05, align="peak", pan=0.0):
    """Place a mono/stereo sound onto a stereo stem, aligning either its peak transient or start to event_time."""
    if sound.ndim == 1:
        snd = sound.astype(np.float32)
        env = make_envelope(len(snd), fade_in, fade_out)
        snd = snd * env * db_to_lin(gain_db)
        peak_idx = int(np.argmax(np.abs(snd))) if align == "peak" else 0
        l_gain = np.cos((pan + 1.0) * np.pi / 4.0)
        r_gain = np.sin((pan + 1.0) * np.pi / 4.0)
        snd_st = np.stack([snd * l_gain, snd * r_gain], axis=1)
    else:
        snd_st = sound.astype(np.float32) * db_to_lin(gain_db)
        peak_idx = int(np.argmax(np.abs(snd_st[:, 0]) + np.abs(snd_st[:, 1]))) if align == "peak" else 0

    start_idx = int(round(event_time * SR)) - peak_idx
    n = len(snd_st)
    s0 = max(0, start_idx)
    e0 = min(len(stem), start_idx + n)
    if e0 <= s0:
        return
    src0 = s0 - start_idx
    src1 = src0 + (e0 - s0)
    stem[s0:e0] += snd_st[src0:src1]


# --- Procedural Cinema Sound Generators ---
def gen_sub_boom(dur=2.4, f0=92.0, f1=34.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    # 0.08s pre-swell then sharp sub drop peak
    freq = f1 + (f0 - f1) * np.exp(-t * 3.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-t * 1.45)
    punch = np.sin(2.0 * np.pi * 140.0 * t) * np.exp(-((t - 0.06) / 0.025) ** 2) * 0.45
    return (body + punch).astype(np.float32)


def gen_whoosh(dur=0.95, seed=42):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    noise = rng.normal(0, 1.0, n).astype(np.float32)
    filt = lowpass_1pole(noise, 520.0) - lowpass_1pole(noise, 95.0)
    bell = np.exp(-((t - dur * 0.48) / (dur * 0.18)) ** 2)
    return (filt * bell * 2.2).astype(np.float32)


def gen_metal_clink(dur=0.65):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    sig = (
        0.55 * np.sin(2 * np.pi * 1480 * t) * np.exp(-t * 14.0)
        + 0.35 * np.sin(2 * np.pi * 2310 * t) * np.exp(-t * 18.0)
        + 0.25 * np.sin(2 * np.pi * 3890 * t) * np.exp(-t * 26.0)
    )
    return sig.astype(np.float32)


def gen_flash_shutter(dur=0.85, seed=7):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    pop = rng.normal(0, 1.0, n).astype(np.float32) * np.exp(-t * 38.0)
    whine = np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 4.5) * 0.12
    sub = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 3.5) * 0.65
    return (lowpass_1pole(pop, 4200.0) * 1.6 + whine + sub).astype(np.float32)


def gen_clock_chime(dur=3.2):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    sig = (
        0.65 * np.sin(2 * np.pi * 220.0 * t) * np.exp(-t * 1.1)
        + 0.35 * np.sin(2 * np.pi * 440.5 * t) * np.exp(-t * 1.8)
        + 0.20 * np.sin(2 * np.pi * 659.2 * t) * np.exp(-t * 2.6)
        + 0.45 * np.sin(2 * np.pi * 55.0 * t) * np.exp(-t * 1.3)
    )
    return sig.astype(np.float32)


def build_music_stem(dur):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # Dark D-minor documentary drone (D2=73.42, A2=110.0, F3=174.61, D3=146.83)
    vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 0.28 * t)
    d2 = np.sin(2 * np.pi * 73.42 * vib * t) * 0.45
    a2 = np.sin(2 * np.pi * 110.0 * t) * 0.25
    d3 = np.sin(2 * np.pi * 146.83 * t + 0.4) * 0.18
    f3 = np.sin(2 * np.pi * 174.61 * t) * 0.12 * np.clip((t - 10.0) / 8.0, 0.0, 1.0)
    # Subtle rhythmic cello pulse starting at 12.4s (the heist)
    pulse_gate = np.clip((t - 12.0) / 2.0, 0.0, 1.0) * (1.0 - np.clip((t - 35.5) / 2.0, 0.0, 1.0))
    pulse = (0.5 + 0.5 * np.sin(2 * np.pi * 1.25 * t)) ** 3 * pulse_gate
    ostinato = np.sin(2 * np.pi * 73.42 * t) * pulse * 0.28
    # Swell toward 24 HOURS (23.6s) and THE EMPTY WALL (31.6s)
    swell = 0.55 + 0.45 * np.clip((t - 16.0) / 14.0, 0.0, 1.0)
    mono = (d2 + a2 + d3 + f3 + ostinato) * swell * make_envelope(n, 1.2, 1.8)
    # Stereo widening via slight phase offset
    left = mono * 0.96 + 0.04 * np.roll(mono, 320)
    right = mono * 0.96 + 0.04 * np.roll(mono, -320)
    return np.stack([left, right], axis=1).astype(np.float32) * db_to_lin(-14.0)


def build_beds_stem(dur):
    n = int(SR * dur)
    rng = np.random.default_rng(1911)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # Dark museum room tone (deep filtered air)
    air_l = lowpass_1pole(rng.normal(0, 0.5, n).astype(np.float32), 240.0)
    air_r = lowpass_1pole(rng.normal(0, 0.5, n).astype(np.float32), 240.0)
    beds = np.stack([air_l, air_r], axis=1) * db_to_lin(-16.0)

    # Subtle mechanical pocket-watch ticking during archive & 24-hours beats (ElevenLabs Brian timings)
    tick_t = np.arange(0.4, 4.5, 0.5).tolist() + np.arange(22.3, 25.3, 0.5).tolist()
    for tt in tick_t:
        tk = np.sin(2 * np.pi * 2800 * np.linspace(0, 0.025, int(SR * 0.025), dtype=np.float32)) * np.exp(-np.linspace(0, 0.025, int(SR * 0.025)) * 180)
        put(beds, tk, tt, gain_db=-20.0, fade_in=0.001, fade_out=0.005, align="peak", pan=-0.15)

    # Muffled echoing footsteps on parquet during Louvre corridor (4.8s..11.2s)
    for ft in np.arange(4.8, 11.2, 0.68):
        step = lowpass_1pole(rng.normal(0, 1.0, int(SR * 0.14)).astype(np.float32), 380.0) * np.exp(-np.linspace(0, 0.14, int(SR * 0.14)) * 28)
        put(beds, step, ft, gain_db=-16.0, fade_in=0.003, fade_out=0.02, align="peak", pan=0.1)

    return beds


def voice_duck_gain(voice_mono, duck_db, attack_s=0.08, release_s=0.40):
    """Compute smooth voice-driven sidechain gain curve."""
    env = np.empty(len(voice_mono), dtype=np.float32)
    a_atk = np.exp(-1.0 / (attack_s * SR))
    a_rel = np.exp(-1.0 / (release_s * SR))
    cur = 0.0
    abs_v = np.abs(voice_mono)
    # Decimate envelope computation by 64x for instant speed, then linear-interp back
    step = 64
    small = abs_v[::step]
    a_atk_s = np.exp(-step / (attack_s * SR))
    a_rel_s = np.exp(-step / (release_s * SR))
    out_s = np.empty(len(small), dtype=np.float32)
    for i, v in enumerate(small):
        if v > cur:
            cur = a_atk_s * cur + (1.0 - a_atk_s) * v
        else:
            cur = a_rel_s * cur + (1.0 - a_rel_s) * v
        out_s[i] = cur
    env = np.interp(np.arange(len(voice_mono)), np.arange(len(small)) * step, out_s).astype(np.float32)
    # Map envelope above threshold (0.015) to duck_db
    activity = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    target_lin = db_to_lin(duck_db)
    return (1.0 - activity * (1.0 - target_lin)).astype(np.float32)[:, None]


def main():
    vo = read_wav_mono(os.path.join(AUD, "vo.mp3"))
    # Normalize voice RMS to roughly -14 LUFS equivalent
    vo_rms = float(np.sqrt(np.mean(vo ** 2)) + 1e-6)
    vo = vo * (db_to_lin(-16.0) / vo_rms)

    dur = len(vo) / SR + 1.1  # clean resonance tail after final word
    n = int(SR * dur)

    stem_voice = np.zeros((n, 2), dtype=np.float32)
    stem_voice[:len(vo), 0] = vo
    stem_voice[:len(vo), 1] = vo

    stem_music = build_music_stem(dur)
    stem_beds = build_beds_stem(dur)
    stem_hits = np.zeros((n, 2), dtype=np.float32)

    # Peak-aligned hits locked to exact ElevenLabs Brian character timestamps
    put(stem_hits, gen_sub_boom(2.4, 95, 34), 0.05, gain_db=-7.5, align="peak")       # Paris, 1911
    put(stem_hits, gen_whoosh(0.95, 11), 4.55, gain_db=-10.0, align="peak")           # Hidden Cut 1 -> Louvre Corridor
    put(stem_hits, gen_whoosh(1.05, 22), 11.50, gain_db=-9.5, align="peak")           # Hidden Cut 2 -> Pillar wipe
    put(stem_hits, gen_metal_clink(0.65), 16.10, gain_db=-12.0, align="peak")         # "four iron hooks"
    put(stem_hits, gen_clock_chime(3.2), 22.25, gain_db=-8.5, align="peak")           # Hidden Cut 3 -> "24 HOURS"
    put(stem_hits, gen_flash_shutter(0.85), 25.35, gain_db=-8.0, align="peak")        # Hidden Cut 4 -> Flash white-out
    put(stem_hits, gen_sub_boom(3.0, 82, 32), 29.50, gain_db=-6.5, align="peak")      # "THE EMPTY WALL" title reveal

    # Voice-driven ducking: music -7 dB, beds -5 dB (80ms attack, 400ms release)
    vo_padded = np.zeros(n, dtype=np.float32)
    vo_padded[:len(vo)] = vo
    stem_music *= voice_duck_gain(vo_padded, duck_db=-7.0, attack_s=0.08, release_s=0.40)
    stem_beds *= voice_duck_gain(vo_padded, duck_db=-5.0, attack_s=0.08, release_s=0.40)

    # Save individual stems for rebalancing
    write_wav_stereo(os.path.join(AUD, "stem_voice.wav"), stem_voice)
    write_wav_stereo(os.path.join(AUD, "stem_music.wav"), stem_music)
    write_wav_stereo(os.path.join(AUD, "stem_beds.wav"), stem_beds)
    write_wav_stereo(os.path.join(AUD, "stem_hits.wav"), stem_hits)

    mix = stem_voice + stem_music + stem_beds + stem_hits
    raw_mix_path = os.path.join(AUD, "mix_raw.wav")
    master_mix_path = os.path.join(AUD, "mix_master.wav")
    write_wav_stereo(raw_mix_path, mix)

    # Single full-film master to -14 LUFS / -1 dBTP
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_mix_path,
         "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-ar", str(SR), "-c:a", "pcm_s24le", master_mix_path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
    )
    print(f"MIX COMPLETE ({dur:.2f}s) -> {master_mix_path}")


if __name__ == "__main__":
    main()
