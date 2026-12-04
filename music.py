"""Synthesize the soundtrack from private/story.json: an upbeat synth-pop loop cut to the cards.

    uv run music.py        -> private/music.wav (48 kHz stereo, -14 LUFS when ffmpeg is present)

120 BPM, one bar = 2 s. Every card lasts a whole number of bars, so each card change lands on a
downbeat with a crash. The first card is the intro (no drums), a card with "drop": true brings in
the full beat after a riser, and the last card fades out.
"""

import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
STORY = HERE / "private" / "story.json"
RAW = HERE / "private" / "music-raw.wav"
OUT = HERE / "private" / "music.wav"

SR = 48000
BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(7)

# A minor: Am F C G, as MIDI notes (pad voicing) and bass roots.
CHORDS = [[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62]]
ROOTS = [45, 41, 48, 43]


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(t / max(attack, 1e-4), 1.0) * np.exp(-t / decay)


def saw(f, n, harmonics):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, harmonics + 1):
        if f * k > SR / 2.2:
            break
        out += np.sin(2 * np.pi * f * k * t) / k
    return out


def add(buf, start, sig, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= buf.shape[1]:
        return
    sig = sig[: buf.shape[1] - i]
    buf[0, i : i + len(sig)] += sig * gain * (1 - max(pan, 0))
    buf[1, i : i + len(sig)] += sig * gain * (1 + min(pan, 0))


def kick(n=int(0.45 * SR)):
    t = np.arange(n) / SR
    freq = 45 + 110 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.22)


def clap(n=int(0.25 * SR)):
    noise = np.diff(rng.standard_normal(n + 1))
    e = env(n, 0.001, 0.08)
    e[: int(0.02 * SR)] *= 1 + 0.6 * np.sin(np.linspace(0, 6 * np.pi, int(0.02 * SR)))
    return noise * e * 0.5


def hat(n=int(0.06 * SR)):
    return np.diff(np.diff(rng.standard_normal(n + 2))) * env(n, 0.0005, 0.018) * 0.35


def crash(n=int(1.8 * SR)):
    return np.diff(rng.standard_normal(n + 1)) * env(n, 0.002, 0.5) * 0.25


def riser(seconds):
    n = int(seconds * SR)
    t = np.linspace(0, 1, n)
    noise = rng.standard_normal(n)
    smooth = np.convolve(noise, np.ones(8) / 8, mode="same")
    sweep = (1 - t) * smooth + t * noise
    return sweep * t**2 * 0.35


def pluck(note, seconds):
    n = int(seconds * SR)
    return saw(hz(note), n, 8) * env(n, 0.002, 0.09)


def pad(chord, seconds):
    n = int(seconds * SR)
    out = np.zeros(n)
    for note in chord:
        for detune in (-0.12, 0.0, 0.12):
            out += saw(hz(note + detune), n, 10)
    fade = np.minimum(np.arange(n) / (0.05 * SR), 1) * np.minimum((n - np.arange(n)) / (0.05 * SR), 1)
    return out * fade / 9


def bass(note, seconds):
    n = int(seconds * SR)
    return (np.sin(2 * np.pi * hz(note) * np.arange(n) / SR) + 0.35 * saw(hz(note), n, 4)) * env(n, 0.004, 0.16)


def sidechain(total):
    """Gain curve that ducks on every beat, like a pad pumping against the kick."""
    t = np.arange(total) / SR
    phase = (t % BEAT) / BEAT
    return 0.35 + 0.65 * np.minimum(phase / 0.45, 1) ** 1.5


def main():
    story = json.loads(STORY.read_text())
    cards = story["cards"]
    bars = [c["bars"] for c in cards]
    total_bars = sum(bars)
    seconds = total_bars * BAR + 2.0
    total = int(seconds * SR)
    drums, music = np.zeros((2, total)), np.zeros((2, total))

    drop = next((i for i, c in enumerate(cards) if c.get("drop")), 1)
    starts = np.cumsum([0] + bars)
    drop_bar = starts[drop]
    outro_bar = starts[-2]
    intro_bars = bars[0]

    for b in range(total_bars):
        t0 = b * BAR
        chord = CHORDS[b % 4]
        full = b >= drop_bar
        drums_on = b >= intro_bars
        add(music, t0, pad(chord, BAR), 0.10 if full else 0.08)
        for i in range(8):  # bass on eighths
            if drums_on:
                add(music, t0 + i * BEAT / 2, bass(ROOTS[b % 4] + (12 if i % 4 == 3 else 0), BEAT / 2), 0.32)
        arp = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 24]
        for i in range(16):  # sixteenth arpeggio
            if full or i % 2 == 0:
                add(music, t0 + i * BEAT / 4, pluck(arp[i % 4], BEAT / 2), 0.07 if full else 0.05, pan=0.3 if i % 2 else -0.3)
        if drums_on:
            for beat in range(4):
                add(drums, t0 + beat * BEAT, kick(), 0.9)
                add(drums, t0 + beat * BEAT + BEAT / 2, hat(), 0.5 if full else 0.3, pan=0.2)
                if full:
                    add(drums, t0 + beat * BEAT + BEAT / 4 * 3, hat(), 0.25, pan=-0.2)
                if beat in (1, 3):
                    add(drums, t0 + beat * BEAT, clap(), 0.55)

    for s in starts[1:-1]:
        add(drums, s * BAR, crash(), 0.6)
    add(music, (drop_bar - 1) * BAR, riser(BAR), 1.0)
    add(drums, drop_bar * BAR, crash(), 0.9)

    music *= np.concatenate([sidechain(total)[None, :]] * 2)
    mix = drums + music
    # Fade the outro card to silence and ring out the final chord.
    t = np.arange(total) / SR
    fade_from, fade_to = outro_bar * BAR + BAR, total_bars * BAR + 1.5
    mix *= np.clip(1 - (t - fade_from) / (fade_to - fade_from), 0, 1) ** 1.5
    mix = np.tanh(mix * 1.4) / 1.4
    mix /= np.abs(mix).max() / 0.9

    pcm = (mix.T * 32767).astype("<i2")
    with wave.open(str(RAW), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed to loudness-normalize the music")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(RAW), "-af", "loudnorm=I=-14:TP=-1:LRA=11",
                    "-ar", str(SR), str(OUT)], check=True)
    print(f"{OUT} ({seconds:.1f}s, {total_bars} bars at {BPM} BPM)")


if __name__ == "__main__":
    main()
