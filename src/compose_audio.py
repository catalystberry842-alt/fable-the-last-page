"""
Original 60-Second Theatrical Anime Film Score & Frame-Synchronized Foley Designer
for "THE LAST PAGE" (Fable 5.5 Launch Film).
- 100% original felt-piano motif & symphonic orchestral score in D Major / B Minor
- Synthesized via FluidSynth + FluidR3_GM.sf2 separated stems (Felt Piano, Strings, Solo Cello,
  French Horns, Concert Harp, Celesta, Timpani/Percussion)
- Custom felt-piano warming EQ, lush concert-hall stereo reverb, and procedural frame-synced foley
  (pre-dawn wind, paw steps, lantern flame, wet sumi ink brush, sifting dust, creaking tower wood,
  explosive fluttering pages, copper shutter crash, sunrise cloud-ring wind, colossal wingbeat!).
"""
import math
import os
import subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile
from midiutil import MIDIFile

SR = 44100
DURATION = 60.0
N_SAMPLES = int(SR * DURATION)
SF2_PATH = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
AUDIO_DIR = "/home/antigravity/fable_film/audio"


def _render_midi_stem(midi_path, wav_path, gain=0.8):
    cmd = [
        "fluidsynth", "-ni", "-g", str(gain), "-r", str(SR),
        "-R", "0", "-C", "0",  # We apply our own cohesive lush concert-hall stereo reverb!
        "-F", wav_path, SF2_PATH, midi_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sr, data = wavfile.read(wav_path)
    assert sr == SR
    arr = data.astype(np.float32) / 32768.0
    if arr.ndim == 1:
        arr = np.column_stack([arr, arr])
    if len(arr) < N_SAMPLES:
        arr = np.vstack([arr, np.zeros((N_SAMPLES - len(arr), 2), dtype=np.float32)])
    return arr[:N_SAMPLES]


def _butter_filter(x, cutoff, btype="low", order=3):
    nyq = 0.5 * SR
    if isinstance(cutoff, (tuple, list)):
        wn = [max(0.0005, min(0.99, c / nyq)) for c in cutoff]
    else:
        wn = max(0.0005, min(0.99, cutoff / nyq))
    b, a = signal.butter(order, wn, btype=btype)
    if x.ndim == 2:
        return np.column_stack([signal.lfilter(b, a, x[:, 0]), signal.lfilter(b, a, x[:, 1])]).astype(np.float32)
    return signal.lfilter(b, a, x).astype(np.float32)


def _concert_hall_reverb(stereo, wet=0.34, decay_s=2.4):
    """Warm stereo algorithmic concert-hall impulse response convolution reverb (FFT-fast!)."""
    ir_len = int(SR * decay_s)
    rng = np.random.default_rng(4242)
    t = np.arange(ir_len, dtype=np.float32) / SR
    # Smooth early reflections + lush warm exponential hall tail
    env = np.exp(-t * (5.2 / decay_s)) * (1.0 - np.exp(-t * 45.0))
    ir_l = rng.standard_normal(ir_len).astype(np.float32) * env
    ir_r = rng.standard_normal(ir_len).astype(np.float32) * env
    # Early warm reflections
    for d_ms, g_l, g_r in [(18, 0.45, 0.32), (31, 0.28, 0.42), (47, 0.35, 0.24), (68, 0.22, 0.28)]:
        idx = int(d_ms * 0.001 * SR)
        if idx < ir_len:
            ir_l[idx] += g_l
            ir_r[idx] += g_r
    # Warm high-frequency absorption in the hall
    ir_l = _butter_filter(ir_l, 4200, "low", order=2)
    ir_r = _butter_filter(ir_r, 4000, "low", order=2)
    norm = np.sqrt(np.sum(ir_l ** 2)) + 1e-6
    ir_l /= norm
    ir_r /= norm

    rev_l = signal.fftconvolve(stereo[:, 0], ir_l, mode="full")[:len(stereo)]
    rev_r = signal.fftconvolve(stereo[:, 1], ir_r, mode="full")[:len(stereo)]
    out = np.column_stack([
        stereo[:, 0] * (1.0 - wet * 0.45) + rev_l * wet,
        stereo[:, 1] * (1.0 - wet * 0.45) + rev_r * wet,
    ]).astype(np.float32)
    return out


def _build_orchestral_stems():
    """
    Compose our 100% ORIGINAL film score in D Major / B Minor (BPM = 60, so 1 beat = 1.000 second!).
    Using BPM=60 gives sample-exact synchronization to every visual shot and beat!
    """
    os.makedirs(AUDIO_DIR, exist_ok=True)

    # --- STEM 1: LONE FELT PIANO (Shots 2, 3, 4 intro, 8 climax octaves, 9 final single note!) ---
    mf_p = MIDIFile(1)
    mf_p.addTempo(0, 0, 60)
    mf_p.addProgramChange(0, 0, 0, 0)  # Acoustic Grand Piano (warmed into Felt Piano via DSP!)

    # Shot 2 & 3 (0:08.0 - 0:18.2): Lone tender felt-piano original Fable Motif!
    # Original motif: F#4(66) -> A4(69) -> D5(74) -> E5(76) -> C#5(73) | B4(71) -> A4(69) -> F#4(66) -> E4(64)
    felt_notes = [
        # (time_s, pitch, dur_s, vel)
        # Warm sparse left-hand fifths/ninths
        (8.0,  50, 3.6, 44), (8.05, 57, 3.5, 38), (8.10, 62, 3.4, 34),  # D3-A3-D4
        # Original Motif Phrase A (curious, gentle!)
        (8.4,  66, 0.85, 58),  # F#4
        (9.2,  69, 0.85, 62),  # A4
        (10.0, 74, 1.50, 66),  # D5
        (11.3, 76, 0.90, 60),  # E5
        (12.1, 73, 1.65, 56),  # C#5
        # Left hand Bm9
        (11.8, 47, 3.4, 42), (11.85, 54, 3.3, 36), (11.90, 61, 3.2, 34),  # B2-F#3-C#4
        # Phrase B (Shot 3 — tender close-up of the fox!)
        (14.1, 71, 0.90, 56),  # B4
        (14.9, 69, 0.85, 54),  # A4
        (15.7, 66, 1.35, 58),  # F#4
        (16.9, 64, 1.60, 48),  # E4 (gentle suspended question!)
        # Left hand Gmaj7 -> A9sus4
        (14.0, 43, 2.8, 40), (14.05, 50, 2.7, 35), (14.10, 59, 2.6, 32),
        (16.8, 45, 2.4, 38), (16.85, 52, 2.3, 33), (16.90, 62, 2.2, 30),

        # Shot 8 CLIMAX (0:44.2 - 0:52.0): THE PIANO MOTIF RETURNS AT FULL SYMPHONIC SCALE (OCTAVES!)
        (44.2, 66, 0.65, 98),  (44.2, 78, 0.65, 102),  # F#4 + F#5
        (44.8, 69, 0.65, 102), (44.8, 81, 0.65, 106),  # A4 + A5
        (45.4, 74, 1.35, 110), (45.4, 86, 1.35, 114),  # D5 + D6!
        (46.7, 76, 0.75, 108), (46.7, 88, 0.75, 112),  # E5 + E6 (wingbeat peak!)
        (47.4, 73, 1.45, 105), (47.4, 85, 1.45, 110),  # C#5 + C#6
        (48.8, 71, 0.70, 100), (48.8, 83, 0.70, 104),  # B4 + B5
        (49.5, 69, 0.65, 96),  (49.5, 81, 0.65, 98),   # A4 + A5
        (50.1, 74, 2.20, 102), (50.1, 86, 2.20, 106),  # Soaring D5 + D6 resolution!
        # Rich resonant bass octaves in piano
        (44.2, 38, 2.4, 92), (44.2, 50, 2.4, 88),
        (46.7, 45, 2.0, 90), (46.7, 57, 2.0, 86),
        (48.8, 43, 1.3, 86), (48.8, 55, 1.3, 82),
        (50.1, 38, 2.8, 84), (50.1, 50, 2.8, 78),

        # SHOT 9 FINALE (0:55.3): ONE SINGLE SOFT, PURE, LUMINOUS PIANO NOTE AS INK TOUCHES THE FINAL PAGE!
        (55.35, 74, 4.4, 54),  # Pure high D5!
        (55.38, 50, 4.3, 28),  # Whisper-soft D3 warm sympathy
        (55.41, 66, 4.2, 24),  # Whisper-soft F#4 warmth
    ]
    for ts, p, d, v in felt_notes:
        mf_p.addNote(0, 0, p, ts, d, v)
    p_mid = os.path.join(AUDIO_DIR, "piano.mid")
    with open(p_mid, "wb") as f:
        mf_p.writeFile(f)
    stem_piano = _render_midi_stem(p_mid, os.path.join(AUDIO_DIR, "piano.wav"), gain=0.95)
    # Transform Shots 2/3 & Shot 9 piano into authentic intimate FELT PIANO (soft warm hammer lowpass!)
    # while letting Shot 8 climax ring out bright and grand!
    t_arr = np.arange(N_SAMPLES, dtype=np.float32) / SR
    felt_ver = _butter_filter(stem_piano, 1550, "low", order=2) * 1.18
    bright_mask = np.clip((t_arr - 43.0) / 1.5, 0.0, 1.0) * np.clip((53.0 - t_arr) / 1.5, 0.0, 1.0)
    stem_piano = felt_ver * (1.0 - bright_mask[:, None]) + stem_piano * bright_mask[:, None]

    # --- STEM 2: ORCHESTRAL STRINGS, CELLO & BRASS (Tremor, Burst, Sunrise Swell, Climax!) ---
    mf_o = MIDIFile(4)
    for tr in range(4):
        mf_o.addTempo(tr, 0, 60)
    mf_o.addProgramChange(0, 0, 0, 48)  # String Ensemble 1
    mf_o.addProgramChange(1, 1, 0, 42)  # Solo Cello (low tremor & tender Shot 3 warmth)
    mf_o.addProgramChange(2, 2, 0, 60)  # French Horns (Sunrise & Climax majesty!)
    mf_o.addProgramChange(3, 3, 0, 46)  # Orchestral Harp + Celesta sparkles

    # Track 0: Strings
    # Faint pre-dawn harmonic whisper (Shot 1)
    mf_o.addNote(0, 0, 69, 3.2, 4.2, 24)  # A4 very quiet
    mf_o.addNote(0, 0, 74, 4.0, 3.5, 20)  # D5 very quiet

    # Shot 5: Low ominous strings building tension (0:25.0 - 0:30.9, HARD CUT TO SILENCE AT 0:31.0!)
    mf_o.addNote(0, 0, 47, 25.0, 5.8, 62)   # B2 low drone
    mf_o.addNote(0, 0, 54, 26.2, 4.6, 58)   # F#3
    mf_o.addNote(0, 0, 58, 27.6, 3.2, 66)   # A#3 tense suspended dissonance!
    mf_o.addNote(0, 0, 60, 29.0, 1.85, 74)  # C4 rising tension right before dead stop!

    # Shot 6 (0:32.0 - 0:39.0): Swirling strings rising into golden dome burst!
    for k, p in enumerate([62, 64, 66, 69, 71, 73, 74, 76, 78, 81]):
        mf_o.addNote(0, 0, p, 32.1 + k * 0.40, 1.4, 58 + k * 4)
    # Golden sunrise burst chord at 0:36.3 (dome shutters open!)
    for p in (50, 57, 62, 66, 74, 78):
        mf_o.addNote(0, 0, p, 36.3, 3.0, 88)

    # Shot 7 (0:39.0 - 0:44.0): FULL ORCHESTRAL SUNRISE SWELL! (Gmaj7 -> A7 -> F#m7 -> Bm7 -> Em9 -> A9sus4)
    sunrise_chords = [
        (39.0, [43, 55, 62, 66, 71, 79], 1.7, 94),  # Gmaj7
        (40.7, [45, 57, 64, 67, 73, 81], 1.6, 98),  # A7
        (42.3, [47, 54, 62, 69, 74, 83], 1.8, 102), # Bm7 -> surging into climax!
    ]
    for ts, notes, dur, vel in sunrise_chords:
        for p in notes:
            mf_o.addNote(0, 0, p, ts, dur, vel)

    # Shot 8 (0:44.0 - 0:52.2): FULL SYMPHONIC CLIMAX!
    climax_chords = [
        (44.1, [38, 50, 57, 66, 74, 81], 2.5, 112),  # Dmaj9!
        (46.6, [45, 57, 64, 73, 76, 85], 2.1, 116),  # A/C# -> wingbeat impact!
        (48.7, [43, 55, 62, 66, 71, 79], 1.4, 108),  # Gmaj7
        (50.1, [38, 50, 57, 66, 74, 86], 3.2, 102),  # Glorious Dmaj9 soaring glide!
    ]
    for ts, notes, dur, vel in climax_chords:
        for p in notes:
            mf_o.addNote(0, 0, p, ts, dur, vel)
    # Gentle warm fading string echo into Shot 9 quiet
    for p in (50, 57, 66):
        mf_o.addNote(0, 0, p, 52.0, 2.8, 42)

    # Track 1: Solo Cello (Shot 3 tender warmth + Shot 5 dark growl + Shot 7/8 bass depth)
    mf_o.addNote(1, 1, 50, 14.2, 3.6, 44)  # D3 tender support
    mf_o.addNote(1, 1, 35, 25.0, 5.85, 84) # B1 deep rumbling cello tremor!
    mf_o.addNote(1, 1, 38, 36.3, 2.8, 86)  # D2
    mf_o.addNote(1, 1, 43, 39.0, 1.7, 92)  # G2
    mf_o.addNote(1, 1, 45, 40.7, 1.6, 94)  # A2
    mf_o.addNote(1, 1, 47, 42.3, 1.8, 96)  # B2
    mf_o.addNote(1, 1, 38, 44.1, 2.5, 104) # D2 climax!
    mf_o.addNote(1, 1, 45, 46.6, 2.1, 106) # A2
    mf_o.addNote(1, 1, 38, 50.1, 3.0, 92)  # D2

    # Track 2: Noble French Horns (Dome opening, Sunrise Swell, and Great Bird Climax!)
    horn_mel = [
        (36.35, 62, 2.6, 84), (36.35, 69, 2.6, 80),
        (39.0,  71, 1.6, 92), (40.7, 73, 1.5, 96), (42.3, 74, 1.8, 100),
        # Doubling the soaring motif in noble French horns at Climax!
        (44.2, 66, 0.65, 98), (44.8, 69, 0.65, 102), (45.4, 74, 1.35, 108),
        (46.7, 76, 0.75, 110), (47.4, 73, 1.45, 104), (48.8, 71, 0.70, 96),
        (49.5, 69, 0.65, 92), (50.1, 74, 2.40, 96),
    ]
    for ts, p, d, v in horn_mel:
        mf_o.addNote(2, 2, p, ts, d, v)

    # Track 3: Concert Harp sparkles (Shot 4 magical bird liftoff, Shot 6 vortex glissando, Shot 7/8 shimmer!)
    # Shot 4: Ink bird coming alive (0:21.5 - 0:24.8)
    for i, p in enumerate([62, 66, 69, 73, 74, 78, 81, 86]):
        mf_o.addNote(3, 3, p, 21.6 + i * 0.28, 1.4, 52 + i * 2)
    # Shot 6: Swirling harp glissando up into golden dome opening!
    scale_d = [50, 52, 54, 57, 59, 62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90]
    for i, p in enumerate(scale_d):
        mf_o.addNote(3, 3, p, 35.2 + i * 0.075, 1.4, 64 + i * 2)
    # Shot 7 & 8: Golden harp waves
    for base_t in (39.1, 41.0, 44.2, 46.8, 50.2):
        for i, p in enumerate([62, 66, 69, 74, 78, 81, 86]):
            mf_o.addNote(3, 3, p, base_t + i * 0.085, 1.6, 78)

    o_mid = os.path.join(AUDIO_DIR, "orch.mid")
    with open(o_mid, "wb") as f:
        mf_o.writeFile(f)
    stem_orch = _render_midi_stem(o_mid, os.path.join(AUDIO_DIR, "orch.wav"), gain=0.72)

    # Enforce razor-clean dead silence on music during the Shot 5 beat of stillness (31.00 - 32.00s)!
    sil_env = np.ones(N_SAMPLES, dtype=np.float32)
    i_s0, i_s1 = int(30.92 * SR), int(31.04 * SR)
    i_e0, i_e1 = int(31.96 * SR), int(32.04 * SR)
    sil_env[i_s0:i_s1] = np.linspace(1.0, 0.0, i_s1 - i_s0)
    sil_env[i_s1:i_e0] = 0.0
    sil_env[i_e0:i_e1] = np.linspace(0.0, 1.0, i_e1 - i_e0)
    stem_orch *= sil_env[:, None]

    # Combine stems with balanced cinema dynamics & warm concert-hall stereo reverb!
    music = stem_piano * 0.86 + stem_orch * 0.78
    music = _concert_hall_reverb(music, wet=0.36, decay_s=2.6)
    # Re-enforce the breathless dead-silence cut at 31.08 - 31.96s so the beat of total stillness is unforgettable!
    sil2 = np.ones(N_SAMPLES, dtype=np.float32)
    j0, j1 = int(31.02 * SR), int(31.14 * SR)
    k0, k1 = int(31.94 * SR), int(32.02 * SR)
    sil2[j0:j1] = np.linspace(1.0, 0.0, j1 - j0)
    sil2[j1:k0] = 0.0
    sil2[k0:k1] = np.linspace(0.0, 1.0, k1 - k0)
    music *= sil2[:, None]
    return music


def _build_foley_track():
    """
    Rich, cinematic procedural stereo foley synchronized to exact 24fps film cues:
      - Pre-dawn high cliff wind & swaying pampas grass
      - Soft tiny fox paw steps on old timber floorboards & lantern wood/flame
      - Delicate fox sniff
      - Wet sumi-e calligraphy brush gliding on thick parchment & tiny flapping paper bird
      - Creaking ancient tower timber, book shudder, sifting dust streams, leaning flame whoosh
      - Explosive book burst, stereo swirling roar of thousands of fluttering paper wings
      - Rusted copper dome shutter crash & metallic echo
      - Sunrise balcony wind & booming expanding cloud-ring shockwave
      - Colossal chest-resonating Great Bird wingbeat & cascading loose pages
      - Quiet drifting pages, paw touch, sumi ink brush, carved hanko seal thump!
    """
    rng = np.random.default_rng(7777)
    foley = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    def add_mono(start_s, sig, pan=0.0, gain=1.0):
        idx = int(start_s * SR)
        if idx >= N_SAMPLES:
            return
        n = min(len(sig), N_SAMPLES - idx)
        if n <= 0:
            return
        gl = gain * math.cos((pan + 1.0) * math.pi * 0.25)
        gr = gain * math.sin((pan + 1.0) * math.pi * 0.25)
        foley[idx:idx + n, 0] += sig[:n] * gl
        foley[idx:idx + n, 1] += sig[:n] * gr

    def noise(dur_s):
        return rng.standard_normal(int(dur_s * SR)).astype(np.float32)

    # 1. SHOT 1 (0:00 - 0:07.2): Pre-dawn high-altitude wind & whispering pampas grass!
    w_n = noise(7.4)
    w_low = _butter_filter(w_n, (140, 480), "band", order=2)
    w_hi = _butter_filter(w_n, (900, 2600), "band", order=2)
    tw = np.arange(len(w_n), dtype=np.float32) / SR
    gust = 0.55 + 0.45 * np.sin(tw * 1.15 - 0.5) * np.cos(tw * 0.45)
    env_w = np.clip(tw / 1.2, 0.0, 1.0) * np.clip((7.3 - tw) / 0.6, 0.0, 1.0)
    foley[:len(w_n), 0] += (w_low * 0.26 + w_hi * 0.05) * gust * env_w
    foley[:len(w_n), 1] += (w_low * 0.24 + w_hi * 0.06) * (0.6 + 0.4 * np.cos(tw * 0.9)) * env_w

    # 2. SHOT 2 (0:07.4 - 0:11.8): Soft delicate fox paw steps on worn wooden floorboards + lantern creak!
    for step_i, ts in enumerate(np.linspace(7.45, 10.95, 11)):
        pan = -0.65 + step_i * 0.065
        st_len = int(0.09 * SR)
        t_st = np.arange(st_len, dtype=np.float32) / SR
        # Warm hollow wooden floor thump + soft pad tap
        thump = np.sin(2 * math.pi * (145 + rng.uniform(-18, 18)) * t_st) * np.exp(-t_st * 48.0)
        tap = _butter_filter(noise(0.09), (600, 1800), "band", order=2) * np.exp(-t_st * 65.0)
        add_mono(ts, thump * 0.14 + tap * 0.08, pan=pan, gain=0.85)
    # Lantern set gently on floor (11.55s)
    t_ls = np.arange(int(0.18 * SR), dtype=np.float32) / SR
    add_mono(11.55, np.sin(2 * math.pi * 120 * t_ls) * np.exp(-t_ls * 26.0) * 0.18, pan=0.05, gain=0.9)

    # Warm subtle candle-flame crackle across Shots 2, 3, 4 (0:08 - 0:24)
    fl_n = _butter_filter(noise(16.0), (180, 620), "band", order=2)
    t_fl = np.arange(len(fl_n), dtype=np.float32) / SR
    add_mono(8.0, fl_n * 0.032 * (0.6 + 0.4 * np.sin(t_fl * 6.5)), pan=0.25, gain=1.0)

    # 3. SHOT 3 (0:15.9 & 0:16.2): Cute tiny fox double sniff!
    for sn_t in (15.88, 16.16):
        sn = _butter_filter(noise(0.14), (1600, 4200), "band", order=2)
        tsn = np.arange(len(sn), dtype=np.float32) / SR
        add_mono(sn_t, sn * np.sin(math.pi * tsn / 0.14) ** 2 * 0.12, pan=0.0, gain=0.9)

    # 4. SHOT 4 (0:18.6 - 0:25.0): Hop onto lectern, paw on parchment, WET INK BRUSH, tiny paper bird flaps!
    # Paw touch on parchment (19.45s)
    t_pt = np.arange(int(0.14 * SR), dtype=np.float32) / SR
    add_mono(19.45, _butter_filter(noise(0.14), (240, 1100), "band", order=2) * np.exp(-t_pt * 32.0) * 0.22, pan=-0.1, gain=0.9)
    # Wet calligraphic sumi-e ink brush gliding smoothly on thick parchment (20.1 - 22.0s)!
    ink_n = _butter_filter(noise(1.95), (900, 3800), "band", order=2)
    t_in = np.arange(len(ink_n), dtype=np.float32) / SR
    ink_env = np.sin(math.pi * t_in / 1.95) * (0.65 + 0.35 * np.sin(t_in * 9.0))
    add_mono(20.08, ink_n * ink_env * 0.14, pan=0.05, gain=1.0)
    # Tiny crisp paper-bird wing flaps peeling off the page (22.9 - 24.9s)!
    for fi in range(9):
        ft = 22.95 + fi * 0.21
        flp = _butter_filter(noise(0.14), (700, 3600), "band", order=2)
        tf = np.arange(len(flp), dtype=np.float32) / SR
        add_mono(ft, flp * np.sin(math.pi * tf / 0.14) ** 1.5 * 0.16 * (1.0 - fi * 0.05), pan=-0.05 + fi * 0.07, gain=1.0)

    # 5. SHOT 5 (0:25.0 - 0:31.0): Tremor, deep creaking tower wood, sifting dust, sideways flame whoosh!
    # Deep resonant wooden tower creak (26.2 - 28.6s)
    t_cr = np.arange(int(2.4 * SR), dtype=np.float32) / SR
    # Pitch-bending resonant creak harmonics
    freq_cr = 72.0 + 26.0 * np.sin(t_cr * 1.4) + 12.0 * np.sin(t_cr * 7.5)
    phase_cr = 2.0 * math.pi * np.cumsum(freq_cr) / SR
    creak = (np.sin(phase_cr) * 0.55 + np.sin(phase_cr * 2.02) * 0.30 + np.sin(phase_cr * 3.07) * 0.15)
    creak *= np.sin(math.pi * t_cr / 2.4) ** 1.2 * (0.6 + 0.4 * np.sin(t_cr * 19.0))
    add_mono(26.2, _butter_filter(creak, 520, "low", order=2) * 0.28, pan=-0.15, gain=1.0)
    # Thin cascading sifting dust hiss (25.3 - 28.2s)
    dust = _butter_filter(noise(2.9), (3200, 8200), "band", order=2)
    t_du = np.arange(len(dust), dtype=np.float32) / SR
    add_mono(25.3, dust * np.sin(math.pi * t_du / 2.9) * 0.08, pan=0.2, gain=0.9)
    # Eerie flame lean whoosh (28.1 - 29.5s)
    fwho = _butter_filter(noise(1.4), (160, 720), "band", order=2)
    t_fw = np.arange(len(fwho), dtype=np.float32) / SR
    add_mono(28.1, fwho * np.sin(math.pi * t_fw / 1.4) * 0.22, pan=0.35, gain=1.0)
    # (31.0 - 32.0s: TOTAL DEAD SILENCE — no foley!)

    # 6. SHOT 6 (0:32.0 - 0:39.0): EXPLOSIVE BOOK SNAP + ROAR OF THOUSANDS OF FLUTTERING PAPER WINGS + DOME SHUTTER CLANG!
    # Sharp explosive snap at 32.00s
    t_sn = np.arange(int(0.45 * SR), dtype=np.float32) / SR
    snap = _butter_filter(noise(0.45), (300, 4800), "band", order=2) * np.exp(-t_sn * 11.0)
    add_mono(32.0, snap * 0.65, pan=0.0, gain=1.0)
    # Swirling stereo roar of thousands of fluttering paper birds (32.05 - 39.2s)!
    fl_dur = 7.2
    fl_l = _butter_filter(noise(fl_dur), (650, 5200), "band", order=2)
    fl_r = _butter_filter(noise(fl_dur), (650, 5200), "band", order=2)
    t_f6 = np.arange(len(fl_l), dtype=np.float32) / SR
    # Rapid flutter amplitude modulation + spiraling stereo pan!
    mod_l = (0.65 + 0.35 * np.sin(t_f6 * 28.0)) * (0.65 + 0.35 * np.sin(t_f6 * 2.2))
    mod_r = (0.65 + 0.35 * np.cos(t_f6 * 31.0)) * (0.65 + 0.35 * np.cos(t_f6 * 2.2))
    env_f6 = np.clip(t_f6 / 0.25, 0.0, 1.0) * np.clip((fl_dur - t_f6) / 0.8, 0.0, 1.0)
    idx6 = int(32.05 * SR)
    n6 = min(len(fl_l), N_SAMPLES - idx6)
    foley[idx6:idx6 + n6, 0] += fl_l[:n6] * mod_l[:n6] * env_f6[:n6] * 0.38
    foley[idx6:idx6 + n6, 1] += fl_r[:n6] * mod_r[:n6] * env_f6[:n6] * 0.38

    # Rusted copper dome shutters wrenching & breaking open at 36.25s!
    t_dm = np.arange(int(1.8 * SR), dtype=np.float32) / SR
    clang = (np.sin(2 * math.pi * 118 * t_dm) * 0.45 +
             np.sin(2 * math.pi * 284 * t_dm) * 0.30 +
             np.sin(2 * math.pi * 512 * t_dm) * 0.20) * np.exp(-t_dm * 2.6)
    boom = np.sin(2 * math.pi * (62 * np.exp(-t_dm * 1.8) + 28) * t_dm) * np.exp(-t_dm * 3.5)
    add_mono(36.25, clang * 0.34 + boom * 0.55 + _butter_filter(noise(1.8), (180, 1600), "band", order=2) * np.exp(-t_dm * 3.8) * 0.35, pan=0.0, gain=1.0)

    # 7. SHOT 7 (0:39.0 - 0:44.2): Exhilarating sunrise mountain wind + BOOMING RING OF WIND across clouds!
    sw_n = noise(5.5)
    t_sw = np.arange(len(sw_n), dtype=np.float32) / SR
    sw_env = np.clip(t_sw / 0.4, 0.0, 1.0) * np.clip((5.4 - t_sw) / 0.8, 0.0, 1.0)
    sw_wind = _butter_filter(sw_n, (220, 1400), "band", order=2) * sw_env * 0.26
    add_mono(39.0, sw_wind, pan=-0.25, gain=0.9)
    add_mono(39.0, _butter_filter(noise(5.5), (240, 1600), "band", order=2) * sw_env * 0.26, pan=0.25, gain=0.9)
    # Expanding cloud-ring shockwave low whoosh (39.4 - 42.6s)
    t_rg = np.arange(int(3.0 * SR), dtype=np.float32) / SR
    ring_sub = np.sin(2 * math.pi * (55 * np.exp(-t_rg * 0.9) + 32) * t_rg) * np.sin(math.pi * t_rg / 3.0) * 0.32
    add_mono(39.4, ring_sub, pan=0.0, gain=1.0)

    # 8. SHOT 8 (0:44.0 - 0:52.0): COLOSSAL GREAT BIRD WINGBEAT (46.8 - 48.6s) + sweeping sky wind & tumbling pages!
    # The ONE ENORMOUS WEIGHTY WINGBEAT!
    t_wb = np.arange(int(2.2 * SR), dtype=np.float32) / SR
    # Chest-resonating low air-displacement thump + colossal parchment-canvas sail whoosh!
    wb_sub = np.sin(2 * math.pi * (78 * np.exp(-t_wb * 2.4) + 30) * t_wb) * np.exp(-t_wb * 2.2) * np.clip(t_wb / 0.06, 0.0, 1.0)
    wb_air = _butter_filter(noise(2.2), (90, 950), "band", order=2) * (np.maximum(0.0, np.sin(math.pi * np.clip(t_wb / 1.4, 0.0, 1.0))) ** 1.4)
    wb_pap = _butter_filter(noise(2.2), (1100, 4800), "band", order=2) * np.exp(-t_wb * 1.8) * (0.6 + 0.4 * np.sin(t_wb * 22.0))
    add_mono(46.85, wb_sub * 0.72 + wb_air * 0.52 + wb_pap * 0.28, pan=-0.1, gain=1.0)
    add_mono(46.92, wb_sub * 0.65 + wb_air * 0.48 + wb_pap * 0.24, pan=0.2, gain=1.0)

    # Trailing loose pages rustling peacefully in the golden slipstream (48.0 - 52.0s)
    tr_p = _butter_filter(noise(4.0), (1200, 5000), "band", order=2)
    t_tr = np.arange(len(tr_p), dtype=np.float32) / SR
    add_mono(48.0, tr_p * np.sin(math.pi * t_tr / 4.0) * 0.14, pan=0.3, gain=0.9)

    # 9. SHOT 9 (0:52.0 - 1:00.0): Quiet breeze, delicate landing pages, paw touch, sumi ink brush, HANKO SEAL THUMP!
    # Gentle sunlit morning breeze
    qb = _butter_filter(noise(7.6), (180, 750), "band", order=2)
    t_qb = np.arange(len(qb), dtype=np.float32) / SR
    add_mono(52.0, qb * 0.06 * np.clip((7.5 - t_qb) / 1.5, 0.0, 1.0), pan=0.0, gain=1.0)
    # Soft drifting paper rustles settling on stone (52.4, 53.1, 53.9s)
    for pt_s, pn in [(52.4, -0.35), (53.15, 0.4), (53.95, 0.05)]:
        pr = _butter_filter(noise(0.28), (1100, 4200), "band", order=2)
        t_pr = np.arange(len(pr), dtype=np.float32) / SR
        add_mono(pt_s, pr * np.sin(math.pi * t_pr / 0.28) ** 2 * 0.11, pan=pn, gain=0.9)
    # Soft paw touch on the last blank page (55.25s)
    t_p9 = np.arange(int(0.12 * SR), dtype=np.float32) / SR
    add_mono(55.25, _butter_filter(noise(0.12), (250, 1100), "band", order=2) * np.exp(-t_p9 * 34.0) * 0.18, pan=-0.15, gain=0.9)
    # Sumi-e brush calligraphy writing 'Fable 5.5' (55.65 - 57.15s)
    br9 = _butter_filter(noise(1.5), (950, 3600), "band", order=2)
    t_b9 = np.arange(len(br9), dtype=np.float32) / SR
    add_mono(55.65, br9 * np.sin(math.pi * t_b9 / 1.5) * 0.11, pan=0.1, gain=0.9)
    # Carved red hanko seal 寓話 pressing firmly into paper (57.28s)!
    t_hk = np.arange(int(0.16 * SR), dtype=np.float32) / SR
    hk = (np.sin(2 * math.pi * 110 * t_hk) * 0.35 + _butter_filter(noise(0.16), (350, 1400), "band", order=2) * 0.25) * np.exp(-t_hk * 36.0)
    add_mono(57.28, hk * 0.55, pan=0.12, gain=1.0)

    # Subtle room/air reverb on foley so it blends organically into the cinema world
    foley = _concert_hall_reverb(foley, wet=0.18, decay_s=1.2)
    # Enforce absolute breathless stillness during Shot 5's dead-silence beat (31.06 - 31.96s)!
    s_mask = np.ones(N_SAMPLES, dtype=np.float32)
    a0, a1 = int(31.00 * SR), int(31.08 * SR)
    b0, b1 = int(31.95 * SR), int(32.00 * SR)
    s_mask[a0:a1] = np.linspace(1.0, 0.0, a1 - a0)
    s_mask[a1:b0] = 0.0
    s_mask[b0:b1] = np.linspace(0.0, 1.0, b1 - b0)
    foley *= s_mask[:, None]
    return foley


def build_final_soundtrack(out_wav="/home/antigravity/fable_film/audio/soundtrack_60s.wav"):
    print("Synthesizing original orchestral + felt piano score...")
    music = _build_orchestral_stems()
    print("Synthesizing frame-synchronized stereo foley...")
    foley = _build_foley_track()

    mix = music * 0.88 + foley * 0.82
    # Gentle cinema fade-in (0.0-0.25s) and peaceful fade-out (59.3-60.0s)
    fade_in = int(0.25 * SR)
    fade_out = int(0.70 * SR)
    mix[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    mix[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)[:, None]

    # Warm analog cinema soft-limiter / master normalization (-1.0 dBFS peak)
    peak = np.max(np.abs(mix)) + 1e-6
    mix = mix / max(1.0, peak * 1.08)
    mix = np.tanh(mix * 1.12) / math.tanh(1.12) * 0.90

    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    wavfile.write(out_wav, SR, pcm)
    print(f"Saved mastered 60.0s theatrical soundtrack to {out_wav} (peak={np.max(np.abs(mix)):.3f})")


if __name__ == "__main__":
    build_final_soundtrack()
