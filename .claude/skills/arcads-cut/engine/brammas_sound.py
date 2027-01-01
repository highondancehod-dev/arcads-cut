"""Add the Brammas soundtrack to a rendered /brammas-reel: an original music bed under the voice, wipe whooshes and caption hits.

usage: python brammas_sound.py <brammas-reel.mp4 rendered with --audio> <cache dir> [out.mp4]
Everything is synthesised here, so there is no licence to clear. The bed ducks under the voice and lifts on the logo and end card.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000


def band(y, lo, hi):
    """Band-limit noise with a soft-edged FFT filter."""
    f = np.fft.rfftfreq(len(y), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(y) * g, len(y))


def music(n):
    """A calm four-chord loop: pad, bass, plucks, soft kick."""
    L, R, beat = np.zeros(n), np.zeros(n), 60 / 96
    rng = np.random.default_rng(3)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(x, at, g, pan=0.0):
        i = int(at * SR)
        if i < n:
            x = x[:n - i]
            L[i:i + len(x)] += x * g * (1 - pan) ** .5
            R[i:i + len(x)] += x * g * (1 + pan) ** .5

    def pluck(m, d=.9):
        x = np.arange(int(d * SR)) / SR
        return sum(np.sin(2 * np.pi * hz(m) * k * x) * np.exp(-x * (4 + 2.4 * k)) / k for k in (1, 2, 3, 4)) * np.minimum(1, x / .004)

    def pad(ms, d):
        x = np.arange(int(d * SR)) / SR
        y = sum(np.sin(2 * np.pi * hz(m + e) * x) + .3 * np.sin(4 * np.pi * hz(m + e) * x) for m in ms for e in (-.06, .05))
        return y * np.minimum(1, x / .5) * np.minimum(1, (d - x) / .6) / len(ms) / 2

    chords, bar, k = [(50, 57, 62, 66), (47, 54, 59, 62), (43, 50, 59, 62), (45, 52, 61, 64)], 4 * beat, 0
    hat = np.arange(int(.05 * SR)) / SR
    while k * bar < n / SR:
        ch, T = chords[k % 4], k * bar
        add(pad(ch, bar + .5), T, .20)
        add(pluck(ch[0] - 12, 1.6), T, .34)
        add(pluck(ch[0] - 12, .8), T + 2.5 * beat, .22)
        for j, m in enumerate((1, 2, 3, 2, 1, 3, 2, 3)):
            add(pluck(ch[m] + 12), T + j * beat / 2, .085, (-.4, .4)[j % 2])
        for j in range(4 if k else 0):
            add(kick(), T + j * beat, .18 if j % 2 else .30)
            add(band(rng.normal(size=len(hat)), 7000, 16000) * np.exp(-hat * 90), T + (j + .5) * beat, .05, .3)
        k += 1
    m = np.stack([L, R])
    return m / np.abs(m).max()


def kick():
    x = np.arange(int(.3 * SR)) / SR
    return np.sin(2 * np.pi * (48 * x + 70 * (1 - np.exp(-x * 28)) / 28)) * np.exp(-x * 13)


def whoosh(seed):
    x = np.arange(int(.62 * SR)) / SR
    p, y = x / .62, np.random.default_rng(seed).normal(size=len(x))
    o = sum(band(y, lo, hi) * np.exp(-((p - at) / .2) ** 2) for lo, hi, at in ((300, 900, .12), (800, 2400, .3), (2000, 6000, .5)))
    return np.stack([o * (1 - p) ** .5, o * p ** .5])


def main():
    video, cache = Path(sys.argv[1]), Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else video.with_name(video.stem + "_music.mp4")
    ev = json.loads((cache / "brammas_sound.json").read_text())
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    n = int((ev["lead"] + ev["end"] + ev["tail"]) * SR)
    v = np.frombuffer(raw, np.float32).astype(float)
    if not len(v):
        sys.exit("the video has no voice: render it with --audio first")
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    fx = np.zeros((2, n))
    for k, at in enumerate(ev["whoosh"]):
        w, i = whoosh(k), max(0, int((at + ev["lead"] - .28) * SR))
        m = min(w.shape[1], n - i)
        if m > 0:
            fx[:, i:i + m] += w[:, :m] * .5
    for at in ev["hit"] + [ev["end"] + .85]:
        w, i = kick(), int((at + ev["lead"]) * SR)
        m = min(len(w), n - i)
        if m > 0:
            fx[:, i:i + m] += w[:m] * .5
    smooth = lambda x, k: np.convolve(x, np.ones(k) / k, "same")
    step = 480                                                        # level tracking at 100 Hz is plenty
    lvl = np.sqrt(smooth((v[:n // step * step].reshape(-1, step) ** 2).mean(1), 10))
    duck = np.interp(np.arange(n), np.arange(len(lvl)) * step, smooth(1 - .55 * np.clip(lvl / .06, 0, 1), 20))
    a, b, d = ev["lead"], ev["lead"] + ev["end"], n / SR
    lift = np.interp(np.arange(n) / SR, [0, a - .2, a + .3, b - .4, b + .3, d - 1.3, d], [2.2, 2.2, 1, 1, 2.3, 2.3, 0])
    mix = np.tanh(v + music(n) * .13 * duck * lift + fx * .30)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR),
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
                   input=mix.T.astype(np.float32).tobytes(), check=True)
    print("OUTPUT", out)


if __name__ == "__main__":
    main()
