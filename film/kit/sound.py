"""Sound: a small synthesiser, for a film's music and its noises.

Nothing is recorded. Every sound is worked out from numbers: tones, hiss, strings that are
plucked, bells that are struck, a room for them to ring in. A film's score.py lays them on a
Mix, at the times its shots happen, and the Mix is written as a .wav file.

    mix = Mix(50.0)
    mix.lay(room(bell(note("E5"), 3.0), wet=0.4), at=12.0, gain=0.5, pan=-0.2)
    mix.lay(pad([note("A2"), note("E3")], 8.0), at=0.0, gain=0.3)
    mix.wav(".build/pao/sound.wav")

A sound is a row of numbers between -1 and 1, 48000 of them a second (RATE); one row for a
sound in the middle, two side by side for left and right. Times are seconds, pitches are
hertz (`note("A4")` is 440), gains are plain multipliers: 0.5 is half as loud.
"""
import math
import wave

import numpy as np
from scipy import signal

RATE = 48000
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note(name):
    """The pitch of a note by its name: "A4" is 440, "C#5" and "Eb3" work too."""
    step = NAMES[name[0].upper()]
    rest = name[1:]
    while rest and rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 440.0 * 2 ** ((step - 9) / 12 + int(rest) - 4)


def count(seconds):
    return max(1, int(round(seconds * RATE)))


def clock(seconds):
    """The time of each number of a sound that long."""
    return np.arange(count(seconds)) / RATE


# ---------------------------------------------------------------- what makes a sound

def tone(pitch, seconds, shape="sine", top=6000.0):
    """A steady tone. `pitch` is a number, or a row of numbers for a tone that slides (see
    `slide`). `shape` is "sine" (pure), "saw" (bright, like a bowed string), "square"
    (hollow, like a reed) or "triangle" (soft). The bright shapes are built from pure tones
    up to `top` hertz, so they do not grate."""
    n = count(seconds)
    f = np.broadcast_to(np.asarray(pitch, np.float64), (n,)) if np.ndim(pitch) else np.full(n, float(pitch))
    phase = 2 * math.pi * np.cumsum(f) / RATE
    if shape == "sine":
        return np.sin(phase)
    out = np.zeros(n)
    most = max(1, int(top / max(float(np.max(f)), 1.0)))
    for k in range(1, most + 1):
        if shape == "saw":
            out += np.sin(k * phase) / k
        elif k % 2:
            out += np.sin(k * phase) / k if shape == "square" else np.sin(k * phase) * (-1) ** (k // 2) / (k * k)
    return out * {"saw": 0.6, "square": 0.8, "triangle": 0.8}[shape]


def slide(a, b, seconds, bend=1.0):
    """A pitch that goes from one to another: a row of numbers for `tone`. `bend` over 1
    leaves late, under 1 leaves early."""
    u = np.linspace(0, 1, count(seconds)) ** bend
    return a * (b / a) ** u


def hiss(seconds, seed=0):
    """Plain noise: all pitches at once. Filter it (`low`, `high`, `band`) into wind, air,
    steam, dust."""
    return np.random.default_rng(seed).uniform(-1, 1, count(seconds))


def pluck(pitch, seconds, bright=0.5, seed=0):
    """A plucked string: a harp, a guzheng, a guitar. `bright` (0 to 1) is how hard the
    nail is."""
    n = count(seconds)
    period = max(2, int(RATE / pitch))
    rng = np.random.default_rng(seed)
    ring_ = rng.uniform(-1, 1, period)
    for _ in range(int(1 + 6 * (1 - bright))):
        ring_ = 0.5 * (ring_ + np.roll(ring_, 1))
    ring_ -= ring_.mean()
    loss = 0.996 ** (220.0 / pitch * 0.5 + 0.5)
    turns = n // period + 2
    out = np.empty(turns * period)
    for k in range(turns):
        out[k * period:(k + 1) * period] = ring_
        ring_ = loss * 0.5 * (ring_ + np.roll(ring_, 1))
    true = RATE / pitch                                       # the string is a whole number of numbers long: stretch it to the pitch asked
    out = np.interp(np.arange(n) * (period / true), np.arange(len(out)), out)
    peak = np.max(np.abs(out)) or 1.0
    return shaped(out / peak, 0.002, seconds, 0.05)


def bell(pitch, seconds, bright=0.6, seed=0):
    """A struck bell, or a glass tapped: a clear note with a shimmer over it that dies
    sooner than the note."""
    t = clock(seconds)
    rng = np.random.default_rng(seed)
    out = np.zeros(len(t))
    for part, loud, lasts in ((1.0, 1.0, 1.0), (2.0, 0.45, 0.7), (2.76, 0.35 * bright, 0.45), (4.07, 0.22 * bright, 0.3),
                              (5.4, 0.18 * bright, 0.2), (8.93, 0.08 * bright, 0.12)):
        if pitch * part > RATE * 0.45:
            continue
        out += loud * np.sin(2 * math.pi * pitch * part * t + rng.uniform(0, 6.28)) * np.exp(-t / (seconds * 0.35 * lasts))
    return shaped(out / 2.0, 0.003, seconds, 0.02)


def pad(pitches, seconds, attack=1.5, release=2.0, warm=1400.0, wide=0.35, seed=0):
    """Held strings: several players on each note, not quite in tune, coming in and going
    out slowly. `pitches` is one or a list (a chord). `warm` is how bright (hertz): lower is
    darker. Gives left and right."""
    pitches = [pitches] if isinstance(pitches, (int, float)) else list(pitches)
    rng = np.random.default_rng(seed)
    n = count(seconds)
    out = np.zeros((n, 2))
    t = clock(seconds)
    for pitch in pitches:
        for _ in range(4):
            off = pitch * 2 ** (rng.uniform(-9, 9) / 1200)
            sway = 1 + 0.003 * np.sin(2 * math.pi * rng.uniform(0.15, 0.5) * t + rng.uniform(0, 6.28))
            one = tone(off * sway, seconds, "saw", top=min(8000.0, warm * 3))
            where = rng.uniform(-wide, wide)
            out[:, 0] += one * math.cos((where + 1) * math.pi / 4)
            out[:, 1] += one * math.sin((where + 1) * math.pi / 4)
    out = low(out, warm) / (2.2 * math.sqrt(len(pitches)))
    return shaped(out, attack, seconds, release)


def thud(seconds=0.25, pitch=70.0, drop=0.5, click=0.15, seed=0):
    """Something soft and heavy landing: a low note that falls as it dies, and the pat of
    the touch. A paw on a floor, a door closing far away, a heart."""
    t = clock(seconds)
    f = pitch * (drop + (1 - drop) * np.exp(-t / (seconds * 0.25)))
    body = np.sin(2 * math.pi * np.cumsum(f) / RATE) * np.exp(-t / (seconds * 0.3))
    pat = low(hiss(seconds, seed), 1800) * np.exp(-t / 0.012) * click
    return shaped(body + pat, 0.001, seconds, seconds * 0.3)


# ---------------------------------------------------------------- what changes a sound

def shaped(sound, attack, seconds=None, release=0.05, hold=None):
    """A sound brought in over `attack` seconds and let go over `release` at its end (or
    after `hold` seconds of it)."""
    n = len(sound)
    env = np.ones(n)
    a = min(n, count(attack)) if attack > 0 else 0
    if a > 1:
        env[:a] = np.sin(np.linspace(0, math.pi / 2, a)) ** 2
    end = n if hold is None else min(n, count(hold))
    r = min(end, count(release)) if release > 0 else 0
    if r > 1:
        env[end - r:end] *= np.cos(np.linspace(0, math.pi / 2, r)) ** 2
    env[end:] = 0
    return sound * (env[:, None] if np.ndim(sound) == 2 else env)


def swell(sound, points):
    """A sound whose loudness follows a line through (time, gain) points: [(0, 0), (4, 1),
    (6, 0.2)] rises for four seconds and falls back."""
    t = np.arange(len(sound)) / RATE
    env = np.interp(t, [p[0] for p in points], [p[1] for p in points])
    return sound * (env[:, None] if np.ndim(sound) == 2 else env)


def _filter(sound, kind, edge, order=2):
    edge = np.clip(np.asarray(edge, np.float64), 20.0, RATE * 0.45)
    sos = signal.butter(order, edge, kind, fs=RATE, output="sos")
    return signal.sosfilt(sos, sound, axis=0)


def low(sound, edge, order=2):
    """Only what is under `edge` hertz: duller, further away, behind a wall."""
    return _filter(sound, "lowpass", edge, order)


def high(sound, edge, order=2):
    """Only what is over `edge` hertz: thinner, lighter."""
    return _filter(sound, "highpass", edge, order)


def band(sound, lowest, highest, order=2):
    """Only what is between two pitches."""
    return _filter(sound, "bandpass", (lowest, highest), order)


def sweep(sound, edges, order=2, steps=12):
    """A `low` whose edge moves along (time, hertz) points: a sound that opens up, or is
    shut away, as it goes."""
    t = np.arange(len(sound)) / RATE
    edge = np.interp(t, [p[0] for p in edges], [p[1] for p in edges])
    rungs = np.geomspace(max(20.0, edge.min()), min(RATE * 0.45, max(edge.max(), edge.min() * 1.01)), steps)
    made = [low(sound, rung, order) for rung in rungs]              # the sound at a ladder of edges, and each moment between two rungs
    where = np.interp(np.log(edge), np.log(rungs), np.arange(steps))
    under = np.clip(where.astype(int), 0, steps - 2)
    part = where - under
    out = np.zeros_like(made[0])
    for k in range(steps - 1):
        here = under == k
        if here.any():
            w = part[here] if np.ndim(sound) == 1 else part[here][:, None]
            out[here] = made[k][here] * (1 - w) + made[k + 1][here] * w
    return out


def echo(sound, delay=0.3, keeps=0.4, times=4):
    """The sound again, and again, each time quieter."""
    step = count(delay)
    out = np.zeros((len(sound) + step * times,) + np.shape(sound)[1:])
    for k in range(times + 1):
        out[k * step:k * step + len(sound)] += sound * keeps ** k
    return out


def room(sound, seconds=2.2, wet=0.3, dark=5000.0, seed=1):
    """The sound in a room that rings for `seconds`: a hall, a dome, a cave. `wet` is how
    much of the ring is mixed in, `dark` (hertz) how dull the ring is. Gives left and
    right, and is longer than the sound by the ring."""
    rng = np.random.default_rng(seed)
    n = count(seconds)
    t = np.arange(n) / RATE
    two = sound if np.ndim(sound) == 2 else np.stack([sound, sound], axis=1)
    out = np.zeros((len(two) + n, 2))
    out[:len(two)] += two * (1 - wet * 0.5)
    for side in range(2):
        ring_ = rng.normal(size=n) * np.exp(-t * 6.9 / seconds)
        ring_[:count(0.004)] *= np.linspace(0, 1, count(0.004))
        ring_ = low(ring_, dark)
        ring_ /= math.sqrt(np.sum(ring_ ** 2))
        rung = signal.fftconvolve(two[:, side], ring_)[:len(out)]
        out[:len(rung), side] += wet * rung
    return out


def squash(sound, drive=1.5):
    """Loud parts pressed down, so that the quiet ones can be turned up: warmer, and it
    never goes over 1."""
    return np.tanh(sound * drive) / math.tanh(drive)


def chorus(notes, shape, gap=0.0):
    """Several notes one after another as one sound: `notes` is a list of (pitch, seconds),
    `shape` makes each (`lambda pitch, seconds: bell(pitch, seconds)`), and `gap` is the
    time from the start of one to the start of the next (its own length, if 0). A pitch of
    None is a rest."""
    made, at, t = [], [], 0.0
    for pitch, seconds in notes:
        if pitch is not None:
            made.append(shape(pitch, seconds))
            at.append(t)
        t += gap or seconds
    length = max((a + len(m) / RATE for a, m in zip(at, made)), default=0.0)
    wide = any(np.ndim(m) == 2 for m in made)
    out = np.zeros((count(length), 2) if wide else count(length))
    for a, m in zip(at, made):
        start = int(round(a * RATE))
        if wide and np.ndim(m) == 1:
            m = np.stack([m, m], axis=1)
        out[start:start + len(m)] += m[:len(out) - start]
    return out


# ---------------------------------------------------------------- the mix

class Mix:
    """A length of silence, left and right, for sounds to be laid on."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.sound = np.zeros((count(seconds), 2))
        self.laid = []                                   # what was laid, and when: for the notes of a film

    def lay(self, sound, at=0.0, gain=1.0, pan=0.0, name=None):
        """Lays a sound on the mix `at` seconds, `gain` times as loud, and to one side:
        `pan` -1 is the left, 0 the middle, 1 the right. What runs past the end is cut off."""
        two = sound if np.ndim(sound) == 2 else np.stack([sound, sound], axis=1)
        angle = (min(1.0, max(-1.0, pan)) + 1) * math.pi / 4
        sides = np.array([math.cos(angle), math.sin(angle)]) * math.sqrt(2)
        start = int(round(at * RATE))
        skip = max(0, -start)
        start = max(0, start)
        room_ = len(self.sound) - start
        if room_ <= 0:
            return self
        part = two[skip:skip + room_]
        self.sound[start:start + len(part)] += part * sides * gain
        self.laid.append((round(at, 3), name or "", round(len(part) / RATE, 2), gain))
        return self

    def mastered(self, peak=0.89, drive=1.2, fade_in=0.0, fade_out=0.0):
        """The mix as it goes to the film: pressed a little so nothing sticks out, brought
        up to a peak just under full, and faded at its ends."""
        out = self.sound
        loud = np.max(np.abs(out)) or 1.0
        out = squash(out / loud, drive)
        out = out / (np.max(np.abs(out)) or 1.0) * peak
        return shaped(out, fade_in, release=fade_out) if fade_in or fade_out else out

    def wav(self, path, **how):
        """Writes the mastered mix as a .wav file: 48000 a second, 16 bits, left and right."""
        write(path, self.mastered(**how))
        return path


def write(path, sound):
    two = sound if np.ndim(sound) == 2 else np.stack([sound, sound], axis=1)
    data = (np.clip(two, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data.tobytes())


def read(path):
    """A .wav file written by this kit, as numbers again (left and right)."""
    with wave.open(str(path), "rb") as kept:
        data = np.frombuffer(kept.readframes(kept.getnframes()), "<i2").astype(np.float64) / 32767
        return data.reshape(-1, kept.getnchannels())


def levels(sound, every=1.0):
    """How loud a sound is, second by second, in decibels under full (0 is as loud as can
    be, -60 is nearly nothing): a list of (time, loudness). Nobody can hear a sound in a
    script, but this can be read."""
    two = sound if np.ndim(sound) == 2 else sound[:, None]
    step = count(every)
    out = []
    for start in range(0, len(two), step):
        part = two[start:start + step]
        rms = math.sqrt(float(np.mean(part ** 2)))
        out.append((start / RATE, round(20 * math.log10(max(rms, 1e-6)), 1)))
    return out


def picture(sound, path, wide=1500, high=420, top=8000.0):
    """A picture of a sound: time across, pitch up (to `top` hertz), brightness for how
    loud; and its outline under it. The next best thing to hearing it."""
    from PIL import Image
    one = sound.mean(axis=1) if np.ndim(sound) == 2 else sound
    f, t, power = signal.spectrogram(one, RATE, nperseg=2048, noverlap=1024)
    keep = f <= top
    db = 10 * np.log10(power[keep] + 1e-12)
    db = np.clip((db - db.max() + 80) / 80, 0, 1)[::-1]
    grey = Image.fromarray((db * 255).astype(np.uint8)).resize((wide, high - 100), Image.BILINEAR)
    out = Image.new("L", (wide, high), 0)
    out.paste(grey, (0, 0))
    step = max(1, len(one) // wide)
    peaks = np.abs(one[:step * wide]).reshape(wide, step).max(axis=1)
    pixels = out.load()
    for x in range(wide):
        reach = min(48, int(peaks[x] * 48))                    # a sound not yet mastered may go over 1
        for y in range(high - 50 - reach, high - 50 + reach + 1):
            pixels[x, y] = 200
    out.save(path)
    return path
