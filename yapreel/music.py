"""A quiet background beat, synthesised from scratch (no samples, no one else's song).
beat(seconds) -> float32 stereo at config.SR: 92 BPM, a 4-bar Am7 - Fmaj7 - Cmaj7 - G6 loop with soft keys,
round bass, kick, snare and swung hats. Turn it off with yapreel.config.MUSIC = False."""
import numpy as np
from .config import SR

BPM = 92
BEAT = 60.0 / BPM
BAR = 4 * BEAT
_rng = np.random.default_rng(11)

# (bass midi note, chord notes)
LOOP = [(45, [57, 60, 64, 67]),      # Am7
        (41, [57, 60, 64, 65]),      # Fmaj7
        (48, [55, 59, 60, 64]),      # Cmaj7
        (43, [55, 59, 62, 64])]      # G6


def _hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def _keys(freq, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t) * np.exp(-t * 4)
    return s * np.minimum(1, t / 0.01) * np.exp(-t / 1.2) * (1 + 0.06 * np.sin(2 * np.pi * 4.5 * t)) * 0.11


def _bass(freq, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.2 * np.sin(4 * np.pi * freq * t)) * _env(n, 0.01, 0.7) * 0.45


def _kick():
    n = int(0.4 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(50 + 80 * np.exp(-t * 30)) / SR) * _env(n, 0.002, 0.14) * 0.9


def _snare():
    n = int(0.25 * SR); noise = _rng.standard_normal(n)
    noise = noise - np.convolve(noise, np.ones(5) / 5, "same")
    return noise * _env(n, 0.001, 0.06) * 0.35


def _hat():
    n = int(0.05 * SR); noise = _rng.standard_normal(n)
    noise = noise - np.convolve(noise, np.ones(3) / 3, "same")
    return noise * _env(n, 0.0005, 0.012) * 0.18


def _add(buf, x, at):
    k = int(at * SR)
    if k >= len(buf): return
    m = min(len(x), len(buf) - k); buf[k:k + m] += x[:m]


def beat(seconds):
    bars = int(np.ceil(seconds / BAR)) + 1
    L = np.zeros(int(bars * BAR * SR) + SR); R = np.zeros_like(L)
    K, S, Hh = _kick(), _snare(), _hat()
    swing = 0.06 * BEAT
    for b in range(bars):
        t0 = b * BAR; root, chord = LOOP[b % len(LOOP)]
        x = _bass(_hz(root), 1.6 * BEAT); _add(L, x, t0); _add(R, x, t0)
        x = _bass(_hz(root + 7), 0.8 * BEAT) * 0.7; _add(L, x, t0 + 2.5 * BEAT); _add(R, x, t0 + 2.5 * BEAT)
        for j, m in enumerate(chord):                        # a soft strum on 1 and a lighter one on the "and" of 2
            x = _keys(_hz(m), 2.5 * BEAT)
            _add(L if j % 2 else R, x, t0 + j * 0.012); _add(R if j % 2 else L, x * 0.7, t0 + j * 0.012)
            _add(L, x * 0.45, t0 + 1.5 * BEAT + j * 0.01); _add(R, x * 0.45, t0 + 1.5 * BEAT + j * 0.01)
        for at in (0, 1.5, 2.25):
            _add(L, K, t0 + at * BEAT); _add(R, K, t0 + at * BEAT)
        for at in (1, 3):
            _add(L, S, t0 + at * BEAT); _add(R, S, t0 + at * BEAT)
        for e in range(8):
            at = t0 + e * BEAT / 2 + (swing if e % 2 else 0); v = 1.0 if e % 2 == 0 else 0.6
            _add(L, Hh * v, at); _add(R, Hh * v * 0.8, at)
    out = np.stack([L, R], axis=1)[: int(seconds * SR)]
    return (out / max(1e-6, np.abs(out).max()) * 0.8).astype(np.float32)
