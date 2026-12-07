"""The sound of PAO: its music and its noises, laid on the film where its shots say.

Nothing is recorded: every sound is made by code (sounds.py, from the kit's instruments in
kit/sound.py). Each is laid at a beat: a named moment of a shot (a cue in its CUES), so that
the sound follows the picture when a shot is moved or timed anew. BEATS says which.

It follows the sound map in STORY.md. The counter's ticks climb to the 5,000 bell. The cold
is low and bare, and the dome is a great still room with air leaving it, far up, in a thin
whistle that creeps higher. The lantern's three notes hang without coming home. In the loft
it is warm, and his heart is heard. When the pane bursts the music stops, and the alarm and
the roar take over; when the helmet closes they go dull and far, and when the airlock opens
they are gone: half a second of nothing at all. Outside there is only what is inside the
helmet, his breath and his heart, until he pats the seed and the tune finds its fourth note.
The pod's beacon calls on the caretakers' note, his heart falls into step with it, and the
5,000 bell rings once more under the title.
"""
import numpy as np

from kit.sound import RATE, Mix, low, note, room, shaped, swell, thud

from . import sounds as s

MASTER = dict(fade_in=0.0, fade_out=0.25)        # a hard open, and at the end only a breath of a fade

BEAT = 15 / 24                                   # every cut falls on one: 96 a minute

# Where each beat of the sound falls: (shot, cue), the cue one of the shot's CUES. Every name
# the score uses is here, and only here.
BEATS = {
    # the vault
    "tick1": ("wake", "tick1"),          # the readout turns to 4,997...
    "tick2": ("wake", "tick2"),          # ...4,998...
    "tick3": ("wake", "tick3"),          # ...4,999
    "rolls": ("wake", "rolls"),          # 5,000
    "dies": ("wake", "dies"),            # the glow strip dies
    "eyes": ("wake", "eyes"),            # his eyes snap open
    "gasp": ("wake", "gasp"),            # a small gasp fogs the glass
    "lid": ("thaw", "lid"),              # the lid hinges up
    "yawn": ("thaw", "yawn"),            # a huge yawn
    "rumble": ("thaw", "rumble"),        # his tummy rumbles
    "pat1": ("thaw", "pat1"),            # he pats it...
    "pat2": ("thaw", "pat2"),            # ...twice
    "rise": ("thaw", "rise"),            # he gets up
    # the dome
    "door": ("dome", "door"),            # the blast door grinds the last of its way open
    "looks": ("dome", "looks"),          # he stops and looks up at the dome
    "takes": ("grove", "takes"),         # he takes a broken stalk from a stump
    "catch1": ("grove", "catch1"),       # tossed paw to paw...
    "catch2": ("grove", "catch2"),
    "throw": ("grove", "throw"),         # ...thrown high...
    "catch3": ("grove", "catch3"),       # ...and caught in both paws
    "bite": ("grove", "bite"),           # one great bite, and it is chalk
    "empty": ("grove", "rumble"),        # his tummy rumbles, and he does not pat it
    "sits": ("grove", "sits"),           # he flops into a sit
    "blink1": ("grove", "blink1"),       # a gold point blinks on high in the tree...
    "blink2": ("grove", "blink2"),
    "blink3": ("grove", "blink3"),       # ...and holds
    "up": ("grove", "looks"),            # he looks up, and up
    # the loft
    "loft": ("capsule", "rises"),        # his head rises, panting, into the gold
    "smack": ("capsule", "smack"),       # a lip smack
    "mouth": ("capsule", "mouth"),       # his mouth opens wide; he holds his breath
    "breath": ("seed", "breath"),        # his breath rolls over the frost
    "heart": ("seed", "heart"),          # his heart, slow
    "last": ("choice", "rumble"),        # his tummy: its last argument
    "closes": ("choice", "closes"),      # his mouth closes
    "tap": ("choice", "tap"),            # his cheek on the glass
    "groan": ("choice", "sway"),         # the lantern sways; the dome groans like a stomach
    "creak": ("choice", "creak"),        # the crack creeps in the window
    "crack": ("choice", "crack"),        # the pane bursts
    "alarm": ("choice", "alarm"),        # the red light, and the alarm
    "calls": ("choice", "blink"),        # a cyan blink from the steel end
    "plan1": ("drawing", "tick1"),       # the drawing, in the caretakers' ticks
    "plan2": ("drawing", "tick2"),
    # the helmet and the airlock
    "jam": ("helmet", "jam"),            # it jams on his ears
    "pop": ("helmet", "pop"),            # and seats
    "latch1": ("helmet", "latch1"),
    "latch2": ("helmet", "latch2"),
    "seal": ("helmet", "readout"),       # the visor's readout wakes: the world goes dull
    "slap": ("helmet", "slap"),          # he slaps the button, and the iris opens
    "silence": ("helmet", "silence"),    # the last air is gone
    "alone": ("helmet", "breath"),       # his breath, alone
    # outside
    "lands": ("ridge", "lands"),         # he lands on the ridge
    "sky": ("ridge", "looks_up"),        # he looks up at the Earth
    "hungry": ("earth", "rumble"),       # his tummy, in the silence
    "seed1": ("earth", "pat1"),          # he pats the seed...
    "seed2": ("earth", "pat2"),          # ...instead of his belly
    "glint": ("earth", "glint"),         # a gold glint: the pod's beacon
    "ping": ("pod", "ping"),             # the pod's lamp blinks
    "leap": ("leap", "leap"),            # he springs up
    "bell": ("leap", "bell"),            # the title is up
    "end": ("leap", "rumble"),           # one tiny rumble
}


def score(film):
    """The film's sound, as a Mix as long as the film."""
    def at(beat, plus=0.0):
        return film.at(*BEATS[beat]) + plus

    mix = Mix(film.seconds)
    end = film.seconds
    slow = 2 * BEAT                                 # one heartbeat every 30 frames

    # ---- the vault: a counter climbing to a bell, and a machine letting go
    mix.lay(shaped(s.drone(at("dies") + 0.6, "A1", cold=1.0), 0.0, release=0.5), 0.0, 0.5, name="the pod's hum")
    mix.lay(s.frost(at("lid")), 0.0, 0.2, pan=-0.1, name="frost")
    for beat, name in zip(("tick1", "tick2", "tick3"), s.TICKS):
        mix.lay(room(s.call(name, soft=0.8), 1.5, wet=0.4), at(beat), 0.32, pan=0.3, name="the counter")
    mix.lay(s.bell5000(), at("rolls"), 0.42, pan=0.2, name="the 5,000 bell")
    mix.lay(s.power_down(), at("dies"), 0.55, name="the pod dies")
    mix.lay(shaped(s.drone(at("door") - at("dies") + 0.8, "A0", cold=0.6), 1.0, release=0.8), at("dies"), 0.24, name="the cold")
    mix.lay(s.heart(beats=1), at("eyes"), 0.5, name="one heartbeat")
    mix.lay(s.gasp(), at("gasp"), 0.32, name="a gasp")
    mix.lay(s.steam(), at("lid"), 0.42, name="the lid")
    mix.lay(s.yawn(1.1), at("yawn"), 0.36, name="a yawn")
    mix.lay(s.rumble(1.1), at("rumble"), 0.55, name="the rumble")
    mix.lay(s.pat(), at("pat1"), 0.45, name="pat")
    mix.lay(s.pat(), at("pat2"), 0.45, name="pat")
    mix.lay(room(s.celesta(note(s.THEME[0]), 2.0, 0.8), 2.4, wet=0.5), at("rise"), 0.22, pan=-0.2, name="the tune's first note")
    mix.lay(room(s.celesta(note(s.THEME[1]), 2.4, 0.8), 2.4, wet=0.5), at("rise", 0.25), 0.22, pan=-0.2, name="and its second, left hanging")

    # ---- the dome: a great still room, and something leaving it, far up
    mix.lay(s.grind(), at("door"), 0.6, name="the blast door")
    mix.lay(s.hall(at("loft") - at("door") + 0.5), at("door", 0.6), 0.3, name="the dome")
    leak = s.whistle(at("crack") - at("door") + 1.0, pitch=2100.0)
    mix.lay(_creeping(leak, at("crack") - at("door")), at("door", 0.3), 0.05, pan=0.5, name="air leaving, far up")
    mix.lay(s.strings(("A1", "E2", "B2", "C3"), 3.2, attack=0.8, release=2.0, seed=1), at("looks"), 0.2, name="the dome, seen")
    mix.lay(s.snap(), at("takes"), 0.38, pan=0.1, name="a stalk taken")
    for k, beat in enumerate(("catch1", "catch2", "throw", "catch3")):
        notes = (("E5", "G5"), ("G5", "C6"), ("A5", "D6"), ("C6", "E6"))[k]
        mix.lay(room(s.harp(notes, gap=0.07), 1.0, wet=0.25), at(beat), 0.22, pan=-0.15 + 0.1 * k, name="the toss")
    mix.lay(s.crump(), at("bite"), 0.62, name="the bite")
    mix.lay(s.sand(), at("bite", 0.08), 0.45, name="dust")
    mix.lay(low(thud(0.6, 60.0), 300), at("bite", 0.08), 0.3, name="it gives")
    mix.lay(s.rumble(0.8, seed=5), at("empty"), 0.36, name="tummy, unpatted")
    mix.lay(s.thump(0.4, 60.0), at("sits"), 0.4, name="he sits")
    for beat in ("blink1", "blink2", "blink3"):
        mix.lay(room(s.call(), 1.8, wet=0.5), at(beat), 0.24, pan=-0.25, name="the lantern, calling")
    mix.lay(s.tune(s.THEME, gap=0.42, soft=0.9), at("up", 0.25), 0.36, pan=-0.15, name="the lantern's tune")
    mix.lay(s.strings(("C2", "G2", "D3", "G3"), at("loft") - at("up") + 1.0, attack=0.9, release=0.9, seed=4), at("up"), 0.15, name="warmth")

    # ---- the loft: the warmest room in the film, and the choice
    mix.lay(s.pant(at("mouth") - at("loft") - 0.3), at("loft"), 0.36, name="panting from the climb")
    mix.lay(s.creak(1.0, seed=3, pitch=80.0), at("loft", 0.4), 0.14, pan=-0.3, name="old wood")
    mix.lay(s.chain(at("crack") - at("loft")), at("loft"), 0.25, pan=0.15, name="the lantern's chain")
    mix.lay(s.strings(("C3", "G3", "D4", "E4"), at("mouth") - at("loft") + 0.4, attack=1.5, release=0.6, seed=6), at("loft"), 0.1, name="the loft")
    mix.lay(s.smack(), at("smack"), 0.4, name="a lip smack")
    mix.lay(s.strings(("G5",), at("closes") - at("mouth") + 0.8, attack=0.6, release=0.8, warm=4000.0, seed=9), at("mouth"), 0.1,
            name="one high note, held")
    mix.lay(shaped(s.drone(at("closes") - at("breath") + 0.5, "A1", cold=0.5), 0.5, release=0.5), at("breath"), 0.14, name="the cold again")
    mix.lay(s.frost(at("heart") - at("breath") + 1.0, many=6.0), at("breath"), 0.1, name="frost, clearing")
    mix.lay(room(s.call(), 1.8, wet=0.5), at("breath"), 0.18, name="a tick")
    mix.lay(s.heart(beats=int((at("crack") - at("heart")) / slow), every=slow), at("heart"), 0.28, name="his heart, slow")
    mix.lay(s.rumble(1.2, seed=7), at("last"), 0.5, name="tummy, at the last")
    mix.lay(s.strings(("G2", "C3", "D3", "G3"), at("groan") - at("closes") + 0.6, attack=0.7, release=0.6, seed=7), at("closes"), 0.15, name="held")
    mix.lay(s.tap(), at("tap"), 0.22, name="cheek to glass")
    mix.lay(s.rumble(1.6, seed=11, down=4.0), at("groan"), 0.7, name="the dome groans like a stomach")
    mix.lay(s.creak(1.4, seed=21, pitch=60.0), at("groan", 0.2), 0.16, name="the lantern's creak")
    mix.lay(s.glass_creak(at("crack") - at("creak")), at("creak"), 0.3, pan=0.4, name="the crack, creeping")

    # ---- the turn: the pane bursts, and the music with it
    mix.lay(s.shatter(), at("crack"), 0.85, pan=0.3, name="the pane bursts")
    mix.lay(low(thud(1.4, 38.0, drop=0.7), 200), at("crack"), 0.7, name="the boom")
    for k, when in enumerate((0.35, 0.7, 1.05)):
        mix.lay(s.flutter(seed=23 + k), at("alarm", when), 0.28, pan=0.4 - 0.3 * k, name="paper torn away")
    air = s.roar(at("silence") - at("crack"), grows=False)
    loud, dull = _split(air, at("seal") - at("crack"))
    mix.lay(loud, at("crack"), 1.0, name="the air going")
    mix.lay(s.muffled(_surge(dull, at("slap") - at("seal"))), at("seal"), 0.75, name="the air going, through the helmet")
    alarm = s.alarm(at("silence") - at("alarm"), every=1.0)
    loud, dull = _split(alarm, at("seal") - at("alarm"))
    mix.lay(loud, at("alarm"), 0.5, name="the alarm")
    mix.lay(s.muffled(dull, 700.0), at("seal"), 0.4, name="the alarm, through the helmet")
    for beat in ("calls", "plan1", "plan2"):
        mix.lay(room(s.call(), 1.6, wet=0.45), at(beat), 0.3, pan=-0.35, name="the caretakers, calling")
    mix.lay(s.flutter(0.9, seed=31), at("plan1"), 0.22, name="the drawing, rattling")

    # ---- the helmet: his own breath, his own heart, a small machine that wakes
    mix.lay(s.squeak(), at("jam"), 0.4, name="ears into the helmet")
    mix.lay(s.pop(), at("pop"), 0.5, name="it seats")
    mix.lay(s.latch(), at("latch1"), 0.4, pan=-0.2, name="a latch")
    mix.lay(s.latch(), at("latch2"), 0.4, pan=0.2, name="a latch")
    mix.lay(s.chirp(), at("seal"), 0.4, name="the readout wakes")
    mix.lay(s.oxygen(), at("seal", 0.1), 0.4, name="air")
    inside = at("silence") - at("seal") - 0.2
    mix.lay(_cut(s.breathing(inside + 0.5, every=1.6), inside), at("seal", 0.2), 0.34, name="breath, quick")
    mix.lay(s.heart(beats=int(inside / BEAT), every=BEAT), at("seal", 0.15), 0.24, name="his heart, quick")
    mix.lay(s.muffled(s.pat()), at("slap"), 0.9, name="the button")
    mix.lay(s.muffled(s.grind(1.0, seed=31), 600.0), at("slap", 0.05), 0.5, name="the iris")

    # ---- the last air is gone: everything laid so far stops dead, rings and all
    _silence(mix, at("silence"))

    # ---- outside: nothing but what is inside the helmet
    mix.lay(shaped(s.breathing(end - at("alone"), every=2.4), 0.3, release=0.5), at("alone"), 0.3, name="breath, alone")
    mix.lay(s.heart(beats=int((at("ping") - at("alone")) / slow), every=slow), at("alone", 0.3), 0.2, name="his heart, slower")
    mix.lay(shaped(s.drone(end - at("alone"), "C1", cold=0.2), 2.0, release=1.0), at("alone"), 0.16, name="the dead Moon")
    mix.lay(s.thump(), at("lands"), 0.4, name="he lands")
    mix.lay(s.strings(("G5",), at("hungry") - at("sky") + 0.3, attack=1.2, release=0.3, warm=4500.0, seed=12), at("sky"), 0.12, name="one high note")
    mix.lay(s.muffled(s.rumble(1.2, seed=13), 900.0), at("hungry"), 0.85, name="tummy, in the silence")
    mix.lay(s.muffled(s.tap(), 1800.0), at("seed1"), 0.4, name="a pat for the seed")
    mix.lay(s.muffled(s.tap(), 1800.0), at("seed2"), 0.4, name="and another")
    mix.lay(s.tune(s.HOME, gap=0.42, soft=1.0), at("seed2"), 0.36, pan=-0.1, name="the tune, home")
    mix.lay(s.earth(end - at("seed2") + 0.5, attack=2.0, release=3.0), at("seed2"), 0.4, name="home")
    mix.lay(s.ping(), at("glint"), 0.28, pan=-0.35, name="the beacon, heard")
    when = at("ping")
    while when < end - 0.3:
        mix.lay(s.ping(), when, 0.24 if when < at("leap") else 0.16, pan=-0.35, name="the beacon")
        when += slow
    mix.lay(s.heart(beats=int((end - at("ping")) / slow) + 1, every=slow), at("ping"), 0.2, name="his heart, in step with it")

    # ---- the leap, and the title
    mix.lay(s.thump(0.5, 48.0), at("leap"), 0.36, name="the leap")
    mix.lay(s.tune(s.HOME, gap=0.55, seconds=3.0, soft=1.0), at("leap", 0.1), 0.32, pan=0.1, name="the tune, in full")
    mix.lay(s.strings(("C3", "E3", "G3", "C4", "E4"), end - at("leap") + 0.5, attack=1.2, release=1.0, warm=2200.0, seed=14), at("leap"), 0.13,
            name="strings")
    mix.lay(s.bell5000(), at("bell"), 0.42, name="the 5,000 bell, again")
    mix.lay(s.muffled(s.rumble(0.6, seed=17), 800.0), at("end"), 0.45, name="one tiny rumble")
    return mix


def _silence(mix, when, let_go=0.02):
    """Everything laid on the mix so far stopped at `when`, its rings and echoes too: the
    cut to the silence of the vacuum. What is laid after it is heard."""
    start = int(when * RATE)
    fall = int(let_go * RATE)
    mix.sound[start:start + fall] *= np.linspace(1.0, 0.0, fall)[:len(mix.sound[start:start + fall]), None]
    mix.sound[start + fall:] = 0.0


def _creeping(sound, seconds):
    """A steady sound made to creep higher as it goes on, the leak's whistle: read faster
    and faster, up to an eighth higher after `seconds`."""
    n = len(sound)
    rate = 1.0 + 0.12 * np.clip(np.arange(n) / RATE / max(seconds, 1e-3), 0.0, 1.5)
    where = np.cumsum(rate)
    where = where[where < n - 1]
    return np.interp(where, np.arange(n), sound)


def _surge(sound, seconds):
    """A sound that holds, then swells up at `seconds`: the roar as the iris opens."""
    lasts = len(sound) / RATE
    return swell(sound, [(0, 0.6), (max(0.0, seconds - 0.05), 0.6), (min(lasts, seconds + 0.4), 1.0), (lasts, 1.0)])


def _cut(sound, seconds):
    """A sound stopped dead at `seconds`, with a few hundredths of a second to let go."""
    return shaped(sound[:int(seconds * RATE)], 0.0, release=0.03)


def _split(sound, seconds):
    """A sound in two: up to `seconds`, and the rest, each faded where it was cut."""
    cut = max(1, min(len(sound) - 1, int(round(seconds * RATE))))
    first, rest = sound[:cut], sound[cut:]
    return shaped(first, 0.0, release=0.05), shaped(rest, 0.05)
