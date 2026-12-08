"""The sounds of the film, each made by code from the kit's few instruments.

Every one is a function that gives the sound (see kit/sound.py: one row of numbers, or two
for left and right, 48,000 a second). score.py lays them on the film. Nothing here is
recorded, and nothing is random that is not seeded: the film sounds the same every time.

The music is in C, and keeps from it until it has earned it. The counter's ticks climb G, A,
B to the 5,000 bell's C. The cold of the vault and the dead dome is A minor, low and bare.
The lantern's tune is three notes, G, C and D, that do not come to rest until the Earth is
seen: then they find their fourth, E. The caretakers' voice is the counter's last tick, B,
which wants the bell; the bell rings again under the title.
"""
import math

import numpy as np

from kit.sound import RATE, band, bell, chorus, clock, count, echo, high, hiss, low, note, pad, pluck, room, shaped, slide, swell, thud, tone

THEME = ("G5", "C6", "D6")               # the lantern's three notes: they hang
HOME = ("G5", "C6", "D6", "E6")          # and with their fourth, home
TICKS = ("G5", "A5", "B5")               # the counter climbing to 5,000
CALL = "B5"                              # the caretakers' voice: the counter's last tick


def _two(sound):
    return sound if np.ndim(sound) == 2 else np.stack([sound, sound], axis=1)


def _grains(seconds, seed, many, low_, high_, lasts=(0.002, 0.012)):
    """Many tiny clicks at random moments: crackle, grit, splinters. `many` a second."""
    rng = np.random.default_rng(seed)
    n = count(seconds)
    out = np.zeros(n)
    for start in rng.integers(0, max(1, n - 2000), int(many * seconds)):
        length = int(rng.uniform(lasts[0], lasts[1]) * RATE)
        grain = rng.uniform(-1, 1, length) * np.exp(-np.arange(length) / (length * 0.25)) * rng.uniform(0.2, 1.0) ** 2
        out[start:start + length] += grain[:n - start]
    return band(out, low_, high_)


# ---------------------------------------------------------------- the vault

def drone(seconds, pitch="B1", cold=1.0):
    """The cold: a low note that beats slowly against itself, and a breath of air over it."""
    f = note(pitch)
    t = clock(seconds)
    body = tone(f, seconds) * 0.55 + tone(f * 1.004, seconds) * 0.45 + 0.28 * tone(f * 1.5 * 0.999, seconds) + 0.12 * tone(f * 2.003, seconds)
    body *= 0.8 + 0.2 * np.sin(2 * math.pi * 0.11 * t)
    air = band(hiss(seconds, 11), 300, 900) * (0.05 + 0.03 * np.sin(2 * math.pi * 0.07 * t + 1.0)) * cold
    left = body + air
    right = body + np.roll(air, 4001)
    return shaped(np.stack([left, right], axis=1) * 0.5, min(2.0, seconds / 3), seconds, min(2.0, seconds / 3))


def frost(seconds, seed=3, many=9.0):
    """Frost creeping and cracking: sparse, small, bright ticks."""
    return _two(_grains(seconds, seed, many, 2500, 9000)) * 0.6


def tick(pitch=2400.0):
    """One digit of a counter turning over."""
    t = clock(0.03)
    return np.sin(2 * math.pi * pitch * t) * np.exp(-t / 0.006) * 0.5


def counter(seconds, every=0.05, seed=1):
    """A counter racing: a tick for every digit, never quite the same."""
    rng = np.random.default_rng(seed)
    out = np.zeros(count(seconds))
    for k in range(int(seconds / every)):
        one = tick(2100.0 + 500.0 * rng.random())
        start = int(k * every * RATE)
        out[start:start + len(one)] += one[:len(out) - start] * (0.6 + 0.4 * rng.random())
    return out


def power_down(seconds=1.6):
    """A machine letting go: its hum sags and is gone."""
    t = clock(seconds)
    hum = tone(slide(196.0, 41.0, seconds, 0.7), seconds, "saw", top=1800.0) * (0.7 + 0.3 * np.sin(2 * math.pi * slide(17.0, 3.0, seconds) * t))
    return shaped(low(hum, 900), 0.02, seconds, seconds * 0.6) * 0.5


def gasp(seconds=0.55):
    """One sharp breath in."""
    air = band(hiss(seconds, 21), 700, 3200)
    return shaped(swell(air, [(0, 0.0), (seconds * 0.55, 1.0), (seconds, 0.0)]) * 0.5, 0.02, seconds, 0.1)


def steam(seconds=2.2, seed=5):
    """The pod's lid letting go: a hiss that opens and thins away, and the knock of its catch."""
    air = high(hiss(seconds, seed), 1800)
    air = swell(air, [(0, 0.0), (0.06, 1.0), (0.5, 0.45), (seconds, 0.0)])
    out = np.zeros(count(seconds))
    knock = thud(0.22, 95.0, click=0.5)
    out[:len(knock)] += knock * 0.9
    return out + air * 0.35


def rumble(seconds=1.0, seed=2, down=1.0):
    """An empty tummy: a low gurgle that wobbles, turns over twice, and trails off. Comic,
    and warm. `down` lowers it: 4 is two octaves down, the dome groaning like a stomach."""
    rng = np.random.default_rng(seed)
    t = clock(seconds)
    wander = (78.0 + 26.0 * np.sin(2 * math.pi * 2.7 * t / down + 0.6) + 12.0 * np.sin(2 * math.pi * 6.1 * t / down)) / down
    body = tone(wander, seconds) + 0.5 * tone(wander * 2.02, seconds) + 0.25 * tone(wander * 3.01, seconds, "triangle")
    lumps = swell(body, [(0, 0.0), (0.08, 1.0), (0.3, 0.35), (0.42, 0.95), (0.62, 0.3), (0.74, 0.7), (seconds, 0.0)] if seconds >= 0.9
                  else [(0, 0.0), (0.08, 1.0), (seconds * 0.5, 0.4), (seconds * 0.65, 0.8), (seconds, 0.0)])
    bubbles = band(rng.uniform(-1, 1, len(t)), 180, 520) * (0.5 + 0.5 * np.sin(2 * math.pi * 11.0 * t)) ** 2
    bubbles = swell(bubbles, [(0, 0.0), (0.1, 0.6), (seconds, 0.0)])
    return (low(lumps, 420) * 0.8 + bubbles * 0.22) * 0.8


def bell5000(seconds=5.0):
    """The 5,000 bell: a struck bell on C, with the C below it, ringing a long time."""
    out = bell(note("C5"), seconds, bright=0.5) + 0.6 * bell(note("C4"), seconds, bright=0.3, seed=2)
    return room(out * 0.8, 3.5, wet=0.4, dark=6000)


def call(pitch=CALL, soft=1.0):
    """A tick on the celesta: the counter, and later the caretakers calling him."""
    return celesta(note(pitch), 1.4, soft)


def yawn(seconds=1.0):
    """A huge yawn, on a soft string glide that rises and lets go."""
    t = clock(seconds)
    voice = tone(slide(note("A3"), note("E4"), seconds, 0.8), seconds, "saw", top=2200.0)
    voice = low(voice * (1 + 0.004 * np.sin(2 * math.pi * 5.0 * t)), 1300)
    air = band(hiss(seconds, 51), 400, 1800) * 0.15
    return swell(voice * 0.3 + air, [(0, 0.0), (seconds * 0.3, 1.0), (seconds * 0.75, 0.8), (seconds, 0.0)])


def smack():
    """A lip smack: two small wet clicks."""
    out = np.zeros(count(0.2))
    for when, pitch in ((0.0, 1500.0), (0.09, 1100.0)):
        t = clock(0.05)
        one = band(hiss(0.05, int(pitch)), pitch * 0.6, pitch * 1.6) * np.exp(-t / 0.008)
        start = count(when)
        out[start:start + len(one)] += one
    return out * 0.6


def pant(seconds, every=0.42, seed=53):
    """Quick breaths after a long climb: in, out, in, out."""
    t = clock(seconds)
    u = (t / every) % 1.0
    puff = band(hiss(seconds, seed), 450, 2400) * np.clip(np.sin(math.pi * u / 0.4), 0, 1) ** 2 * (u < 0.4)
    puff += band(hiss(seconds, seed + 1), 300, 1600) * np.clip(np.sin(math.pi * (u - 0.5) / 0.38), 0, 1) ** 2 * (u >= 0.5) * (u < 0.88) * 0.8
    return shaped(puff * 0.45, 0.05, seconds, min(1.0, seconds / 3))


def chain(seconds, seed=57):
    """The lantern's chain ticking as it swings: small metal clicks, now and then."""
    return _two(_grains(seconds, seed, 3.0, 2600, 8000, lasts=(0.004, 0.02))) * 0.5


def glass_creak(seconds=0.7, seed=61):
    """A pane about to go: a tight, ticking creak that quickens."""
    rng = np.random.default_rng(seed)
    out = np.zeros(count(seconds))
    when = 0.0
    while when < seconds - 0.03:
        t = clock(0.025)
        one = np.sin(2 * math.pi * rng.uniform(2600.0, 4200.0) * t) * np.exp(-t / 0.004) * rng.uniform(0.4, 1.0)
        start = count(when)
        out[start:start + len(one)] += one[:len(out) - start]
        when += 0.09 * (1.0 - 0.8 * when / seconds) + rng.uniform(0.0, 0.02)
    return out * 0.5


def oxygen(seconds=0.9, seed=67):
    """The helmet filling with air: a soft hiss that settles."""
    air = band(hiss(seconds, seed), 1200, 6000)
    return swell(air, [(0, 0.0), (0.05, 1.0), (seconds * 0.4, 0.5), (seconds, 0.0)]) * 0.3


def pat():
    """A paw patting a belly."""
    return thud(0.16, 120.0, drop=0.6, click=0.35)


def step(seed=0, heavy=1.0):
    """One of Pao's steps."""
    return thud(0.2, 74.0 + 9.0 * math.sin(seed * 2.1), click=0.12, seed=seed) * heavy


# ---------------------------------------------------------------- the dome

def grind(seconds=2.4, seed=7):
    """The blast door: steel that has not moved in five thousand years. A low grinding, a
    groan above it, and the boom when it stops."""
    t = clock(seconds)
    floor = low(hiss(seconds, seed), 130) * (0.6 + 0.4 * np.sin(2 * math.pi * 13.0 * t) ** 2) * 2.2
    groan = band(tone(slide(110.0, 78.0, seconds, 1.4) * (1 + 0.03 * np.sin(2 * math.pi * 5.0 * t)), seconds, "saw", top=2400.0), 180, 1400) * 0.35
    squeal = band(tone(slide(700.0, 940.0, seconds, 0.6) * (1 + 0.012 * np.sin(2 * math.pi * 23.0 * t)), seconds, "square", top=5000.0), 600, 2600) * 0.05
    moving = swell(floor + groan + squeal, [(0, 0.0), (0.15, 1.0), (seconds - 0.35, 0.8), (seconds - 0.2, 0.0), (seconds, 0.0)])
    boom = thud(0.9, 46.0, drop=0.45, click=0.3)
    start = count(seconds - 0.3)
    moving[start:start + len(boom)] += boom[:len(moving) - start] * 1.2
    return room(moving * 0.5, 2.6, wet=0.35, dark=2200)


def hall(seconds, seed=9):
    """The dome's stillness: a great room with nothing in it."""
    air = low(hiss(seconds, seed), 260) * 0.5 + band(hiss(seconds, seed + 1), 500, 1300) * 0.06
    left, right = air, np.roll(air, 7919)
    return shaped(np.stack([left, right], axis=1) * 2.0, min(1.5, seconds / 3), seconds, min(1.5, seconds / 3))


def whistle(seconds, seed=4, pitch=2300.0):
    """Air leaving through a crack, far overhead: thin, high, never steady."""
    t = clock(seconds)
    drift = pitch * (1 + 0.05 * np.sin(2 * math.pi * 0.31 * t) + 0.02 * np.sin(2 * math.pi * 1.7 * t + 1.0))
    reed = tone(drift, seconds) * 0.25 + band(hiss(seconds, seed), pitch * 0.8, pitch * 1.25, order=1) * 0.9
    reed *= 0.6 + 0.4 * np.sin(2 * math.pi * 0.23 * t + 0.4) ** 2
    return shaped(reed * 0.3, min(1.0, seconds / 3), seconds, min(1.0, seconds / 3))


def snap():
    """A dry stalk breaking."""
    t = clock(0.09)
    crack = band(hiss(0.09, 31), 900, 6000) * np.exp(-t / 0.012)
    return crack * 0.9 + thud(0.09, 180.0, click=0.6) * 0.5


def crump(seconds=0.35, seed=8):
    """A bite into chalk: it gives, and crumbles."""
    t = clock(seconds)
    give = low(hiss(seconds, seed), 700) * np.exp(-t / 0.05) * 1.4
    grit = _grains(seconds, seed + 1, 160, 1200, 7000) * np.exp(-t / 0.14) * 1.5
    return give + grit


def sand(seconds=1.8, seed=6):
    """Dust running out between his paws, and settling."""
    t = clock(seconds)
    fall = high(hiss(seconds, seed), 3200) * (0.6 + 0.4 * np.sin(2 * math.pi * 19.0 * t + np.sin(2 * math.pi * 1.3 * t)) ** 2)
    grit = _grains(seconds, seed + 1, 60, 2000, 9000)
    return swell(fall * 0.28 + grit * 0.8, [(0, 0.0), (0.05, 1.0), (seconds * 0.4, 0.5), (seconds, 0.0)])


def scuff(seconds=0.35, seed=12):
    """A paw raking dry silt."""
    return swell(band(hiss(seconds, seed), 500, 3800), [(0, 0.0), (0.04, 1.0), (seconds * 0.5, 0.5), (seconds, 0.0)]) * 0.4


def celesta(pitch, seconds=2.4, soft=1.0):
    """The lantern's instrument: a small bell struck softly, with the octave above it faint."""
    out = bell(pitch, seconds, bright=0.35)
    above = bell(pitch * 2, seconds * 0.6, bright=0.2, seed=3)
    out[:len(above)] += 0.22 * above
    return out * soft


def tune(names=THEME, gap=0.62, seconds=2.6, soft=1.0, wet=0.45):
    """Some notes on the celesta, one after another, in a room that rings."""
    played = chorus([(note(n), seconds) for n in names], lambda pitch, lasts: celesta(pitch, lasts, soft), gap=gap)
    return room(played, 3.2, wet=wet, dark=6500)


def strings(names, seconds, attack=1.5, release=2.0, warm=1300.0, seed=0):
    """A held chord on strings, by the names of its notes."""
    return pad([note(n) for n in names], seconds, attack=attack, release=release, warm=warm, seed=seed)


def harp(names, gap=0.11, seconds=1.4, bright=0.45):
    """Quick plucked notes: bustle, a small hope."""
    played = chorus([(note(n), seconds) for n in names], lambda pitch, lasts: pluck(pitch, lasts, bright=bright), gap=gap)
    return room(played, 1.6, wet=0.25)


def creak(seconds=1.1, seed=14, pitch=92.0):
    """Rope and old wood taking weight: it sticks, and slips, and sticks."""
    rng = np.random.default_rng(seed)
    t = clock(seconds)
    slips = np.cumsum(rng.uniform(0.3, 1.7, len(t)) * (0.5 + 0.5 * np.sin(2 * math.pi * 2.3 * t + rng.uniform(0, 6))) ** 3) / RATE
    saw = 2 * ((slips * pitch) % 1.0) - 1
    voice = band(saw, 320, 1500) * (0.5 + 0.5 * np.sin(2 * math.pi * 1.1 * t + 2.0)) ** 2
    return shaped(voice * 0.5, 0.05, seconds, 0.25)


def clack():
    """A plank dropping away, and striking something far below."""
    knock = band(hiss(0.12, 41), 400, 2400) * np.exp(-clock(0.12) / 0.02)
    return echo(knock + thud(0.12, 210.0, click=0.3) * 0.6, delay=0.42, keeps=0.28, times=2)


# ---------------------------------------------------------------- the loft

def heart(beats=4, every=1.0):
    """A slow heartbeat: two soft knocks, and a wait."""
    out = np.zeros(count(beats * every + 0.4))
    for k in range(beats):
        for when, loud, pitch in ((0.0, 1.0, 58.0), (0.26, 0.7, 50.0)):
            one = thud(0.22, pitch, drop=0.6, click=0.05, seed=k)
            start = count(k * every + when)
            out[start:start + len(one)] += one[:len(out) - start] * loud
    return low(out, 240)


def tap():
    """Glass touched: his cheek on the capsule."""
    return bell(note("A6"), 0.5, bright=0.25) * 0.4


def shatter(seconds=2.2, seed=17):
    """A pane of the dome bursting: a crack like thunder, and a rain of glass after it."""
    rng = np.random.default_rng(seed)
    n = count(seconds)
    t = clock(seconds)
    crack = hiss(seconds, seed) * np.exp(-t / 0.03) * 1.6 + low(hiss(seconds, seed + 1), 300) * np.exp(-t / 0.35) * 2.2
    boom = np.zeros(n)
    low_note = thud(1.4, 38.0, drop=0.4, click=0.2)
    boom[:len(low_note)] += low_note * 1.6
    rain = np.zeros(n)
    for _ in range(90):
        start = int(rng.uniform(0.02, seconds * 0.7) ** 1.0 * RATE)
        length = rng.uniform(0.08, 0.5)
        chime = bell(rng.uniform(2400.0, 8200.0), length, bright=1.0, seed=int(rng.integers(1 << 30))) * rng.uniform(0.1, 0.6) * math.exp(-start / RATE / 0.8)
        rain[start:start + len(chime)] += chime[:n - start]
    return room(crack * 0.5 + boom + rain * 0.5, 2.8, wet=0.4, dark=7000)


def alarm(seconds, every=1.0):
    """The dome's alarm: two soft notes, over and over. Not shrill: it is tired too."""
    t = clock(seconds)
    u = (t / every) % 1.0
    first, second = (u < 0.36), (u >= 0.5) & (u < 0.86)
    voice = low(tone(note("Eb5"), seconds, "square", top=3000.0), 1900) * first + low(tone(note("A4"), seconds, "square", top=3000.0), 1900) * second
    gate = np.minimum(1.0, np.minimum(np.where(first, u, u - 0.5) / 0.03, (np.where(first, 0.36 - u, 0.86 - u)) / 0.05)).clip(0, 1) * (first | second)
    return room(voice * gate * 0.22, 1.8, wet=0.3, dark=3000)


def roar(seconds, seed=19, grows=True):
    """Air pouring out of the dome: the whistle grown into a wind that fills everything."""
    t = clock(seconds)
    wind = low(hiss(seconds, seed), 1200) * 0.9 + band(hiss(seconds, seed + 1), 900, 3600) * (0.4 + 0.3 * np.sin(2 * math.pi * 0.9 * t) ** 2)
    shape = [(0, 0.0), (seconds * 0.85, 1.0), (seconds, 1.0)] if grows else [(0, 0.0), (min(0.5, seconds / 4), 1.0), (seconds, 1.0)]
    wind = swell(wind, shape)
    return np.stack([wind, np.roll(wind, 3001)], axis=1) * 0.55


def flutter(seconds=0.6, seed=23):
    """Paper torn off a wall by the wind."""
    t = clock(seconds)
    return band(hiss(seconds, seed), 900, 5200) * (0.5 + 0.5 * np.sin(2 * math.pi * 27.0 * t)) ** 4 * np.exp(-t / (seconds * 0.5)) * 0.5


# ---------------------------------------------------------------- the helmet, and the silence

def squeak(seconds=0.5):
    """Rubber forced over two round ears."""
    t = clock(seconds)
    rise = slide(520.0, 1350.0, seconds, 1.6) * (1 + 0.02 * np.sin(2 * math.pi * 31.0 * t))
    return shaped(band(tone(rise, seconds, "saw", top=6000.0), 500, 3600) * 0.3, 0.03, seconds, 0.05)


def pop():
    """The helmet seating."""
    t = clock(0.12)
    return np.sin(2 * math.pi * slide(260.0, 720.0, 0.12, 0.5) * t) * np.exp(-t / 0.025) * 0.9


def latch():
    """A steel catch closing."""
    t = clock(0.07)
    return (band(hiss(0.07, 27), 1800, 7500) * np.exp(-t / 0.006) + 0.5 * np.sin(2 * math.pi * 3100.0 * t) * np.exp(-t / 0.015)) * 0.7


def chirp():
    """The helmet's readout coming alive: two small rising notes."""
    return chorus([(note("E6"), 0.12), (note("B6"), 0.3)], lambda pitch, lasts: shaped(tone(pitch, lasts) * np.exp(-clock(lasts) / 0.08), 0.004, lasts, 0.02), gap=0.09) * 0.35


def breathing(seconds, every=2.6, seed=29, close=1.0):
    """His breath inside the helmet: all there is to hear when the air is gone. In, and out,
    and the small hum of the pack."""
    t = clock(seconds)
    u = (t / every) % 1.0
    air_in = band(hiss(seconds, seed), 500, 2100) * np.clip(np.sin(math.pi * u / 0.42), 0, 1) ** 1.5 * (u < 0.42)
    air_out = band(hiss(seconds, seed + 1), 280, 1300) * np.clip(np.sin(math.pi * (u - 0.5) / 0.46), 0, 1) ** 1.2 * (u >= 0.5) * (u < 0.96)
    hum = tone(118.0, seconds) * 0.012 + tone(236.5, seconds) * 0.006
    return (air_in * 0.5 + air_out * 0.42) * close + hum


def muffled(sound, edge=420.0):
    """A sound heard through a helmet, or through a wall: only the low of it."""
    return low(sound, edge, order=4)


# ---------------------------------------------------------------- outside

def earth(seconds, attack=3.0, release=4.0):
    """Home: the chord the film has been waiting for. C, open and wide, with a ninth in it,
    and very high above it a held note like light."""
    chord = strings(("C2", "G2", "C3", "E3", "G3", "D4"), seconds, attack=attack, release=release, warm=1700.0, seed=5)
    light = strings(("G5", "C6"), seconds, attack=attack * 1.5, release=release, warm=5200.0, seed=6) * 0.16
    t = clock(seconds)
    sub = shaped(tone(note("C1"), seconds) * 0.35, attack, seconds, release)
    return chord + light + np.stack([sub, sub], axis=1) * (0.8 + 0.2 * np.sin(2 * math.pi * 0.1 * t))[:, None]


def ping(seconds=1.6, pitch=CALL):
    """The escape pod's beacon, as his helmet hears it: one small clear note, far away, on
    the caretakers' note."""
    note_ = shaped(tone(note(pitch), 0.5) * np.exp(-clock(0.5) / 0.09), 0.004, 0.5, 0.05) * 0.5
    return room(echo(note_, delay=0.31, keeps=0.3, times=2), seconds, wet=0.5, dark=5000)


def thump(seconds=0.5, pitch=52.0):
    """A soft landing, felt through his feet rather than heard."""
    return low(thud(seconds, pitch, drop=0.5, click=0.02), 160) * 0.9


def swoosh(seconds=1.2, seed=33):
    """The title arriving: a breath of air from nowhere."""
    air = band(hiss(seconds, seed), 300, 4200)
    return swell(air, [(0, 0.0), (seconds * 0.7, 1.0), (seconds, 0.0)]) * 0.25
