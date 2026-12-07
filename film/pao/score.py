"""The sound of PAO: its music and its noises, laid on the film where its shots say.

Nothing is recorded: every sound is made by code (sounds.py, from the kit's instruments in
kit/sound.py). Each is laid at a beat: a named moment of a shot (a cue in its CUES), so that
the sound follows the picture when a shot is moved or timed anew. BEATS says which.

The music is in D, and keeps from it until it has earned it. The vault and the dead dome
are B minor, low and bare. The lantern's three notes (F#, A, E) hang without coming home;
they come home (F#, A, D) when Pao hugs the seed instead of eating it, and again when he
sees the Earth. When the dome bursts the music stops. When the helmet closes the world goes
dull and far, and when the airlock opens it is gone: in the vacuum there is only what is
inside the helmet, his breath and his heart, until the Earth rises and the chord the film
has been waiting for comes in under it.
"""
import numpy as np

from kit.sound import Mix, low, note, room, shaped, swell, thud, tone

from . import sounds as s

MASTER = dict(fade_in=0.0, fade_out=1.2)

# Where each beat of the sound falls: (shot, cue), the cue one of the shot's CUES (or a
# number of seconds into it). Every name the score uses is here, and only here.
BEATS = {
    # the vault
    "count": ("wake", "count"),          # the readout's digits begin to race
    "rolls": ("wake", "rolls"),          # the years roll over to 5,000
    "dies": ("wake", "dies"),            # the pod's last power goes
    "eyes": ("wake", "eyes"),            # his eyes open
    "lid": ("rise", "lid"),              # the lid lets go
    "sits": ("rise", "sits"),            # he sits up
    "rumble": ("rise", "rumble"),        # his tummy rumbles
    "pat": ("rise", "pat"),              # he pats it, twice
    # the dome
    "door": ("reveal", "door"),          # the blast door grinds open
    "reveal": ("reveal", "dome"),        # the whole dome is seen
    "walk": ("grove", "walk"),           # he waddles into the grove...
    "stops": ("grove", "stops"),         # ...and stops at a stalk
    "bite": ("grove", "bite"),           # he bites it
    "crumble": ("grove", "crumble"),     # it falls to dust
    "empty": ("grove", "empty"),         # his tummy rumbles, and he does not pat it
    "glint": ("lantern", "glint"),       # the lantern's gold, far above
    "climb": ("climb", "climb"),         # up the tree
    "plank": ("climb", "plank"),         # a plank drops away
    # the loft
    "loft": ("seed", "loft"),            # in, and warm
    "seed": ("seed", "seed"),            # he sees the capsule
    "mouth": ("seed", "mouth"),          # he lifts it to his mouth
    "close": ("choice", "close"),        # his mouth closes
    "hug": ("choice", "hug"),            # he hugs it
    # the turn
    "crack": ("crack", "crack"),         # the pane bursts
    "alarm": ("crack", "alarm"),         # the alarm begins
    "squeeze": ("helmet", "squeeze"),    # his head into the helmet
    "seal": ("helmet", "seal"),          # it seats: the world goes dull
    "button": ("airlock", "button"),     # he slaps the button
    "iris": ("airlock", "iris"),         # the iris opens
    "vacuum": ("airlock", "vacuum"),     # the last air is gone
    # outside
    "land": ("moon", "land"),            # he lands on the crown
    "earth": ("moon", "earth"),          # the Earth is seen
    "beacon": ("moon", "beacon"),        # the pod's green light
    "home": ("ending", "pat"),           # he pats the seed
    "leaps": ("ending", "leaps"),        # he bounds away
    "title": ("ending", "title"),        # the title
}


def score(film):
    """The film's sound, as a Mix as long as the film."""
    def at(beat, plus=0.0):
        return film.at(*BEATS[beat]) + plus

    mix = Mix(film.seconds)
    end = film.seconds

    # ---- the vault: the cold, a counter, a machine letting go
    hum = shaped(s.drone(at("dies") + 0.3, "B1", cold=1.0), 0.8, release=0.3)
    mix.lay(hum, 0.0, 0.5, name="the pod's hum")
    mix.lay(s.counter(at("rolls") - at("count")), at("count"), 0.22, pan=0.35, name="the counter")
    mix.lay(s.latch(), at("rolls"), 0.45, pan=0.35, name="5,000")
    mix.lay(s.power_down(), at("dies"), 0.55, name="the pod dies")
    mix.lay(shaped(s.drone(at("door") - at("dies") + 1.0, "B0", cold=0.6), 1.5, release=1.0), at("dies"), 0.22, name="the cold")
    mix.lay(s.frost(at("lid") - at("dies")), at("dies"), 0.2, pan=-0.1, name="frost")
    mix.lay(s.gasp(), at("eyes"), 0.32, name="a breath")
    mix.lay(room(s.celesta(note("F#5"), 3.0, soft=0.6), 3.0, wet=0.6), at("eyes", 0.15), 0.16, pan=-0.3, name="the first note")
    mix.lay(s.steam(), at("lid"), 0.42, name="the lid")
    mix.lay(s.creak(0.8, seed=2, pitch=70.0), at("sits"), 0.18, name="he sits up")
    mix.lay(s.rumble(1.1), at("rumble"), 0.5, name="tummy")
    for k in range(2):
        mix.lay(s.pat(), at("pat", 0.28 * k), 0.45, name="pat")

    # ---- the dome: a great still room, and something leaving it, far up
    mix.lay(s.grind(), at("door"), 0.6, name="the blast door")
    hush = shaped(s.hall(at("crack") - at("door") + 0.5), 1.8, release=0.4)
    mix.lay(hush, at("door", 0.6), 0.32, name="the dome")
    mix.lay(shaped(s.whistle(at("crack") - at("reveal")), 3.0, release=0.2), at("reveal"), 0.045, pan=0.5, name="the crack, far up")
    mix.lay(s.strings(("B1", "F#2", "C#3", "D3", "F#3"), 4.5, attack=2.2, release=2.5, seed=1), at("reveal"), 0.2, name="the dome, seen")
    mix.lay(s.strings(("G1", "D2", "B2", "F#3", "A3"), 4.5, attack=2.0, release=3.0, seed=2), at("reveal", 3.4), 0.17, name="and its stillness")
    _steps(mix, at("walk"), at("stops"), heavy=0.55, gain=0.24)
    mix.lay(s.snap(), at("bite", -0.6), 0.35, pan=0.1, name="he breaks a stalk free")
    mix.lay(s.crump(), at("bite"), 0.6, name="the bite")
    mix.lay(s.sand(), at("crumble"), 0.42, name="dust")
    mix.lay(low(thud(0.6, 60.0), 300), at("crumble"), 0.3, name="it gives")
    mix.lay(s.rumble(1.0, seed=5), at("empty"), 0.42, name="tummy, unpatted")
    mix.lay(s.strings(("B1", "F#2", "D3"), 3.4, attack=0.8, release=2.0, seed=3), at("empty", 0.3), 0.16, name="nothing")

    # ---- the lantern, and the climb to it
    mix.lay(s.tune(s.THEME, soft=0.9), at("glint"), 0.38, pan=-0.15, name="the lantern's tune")
    mix.lay(s.strings(("D2", "A2", "F#3", "A3"), 5.0, attack=1.8, release=2.5, seed=4), at("glint", 0.2), 0.13, name="warmth")
    for k, names in enumerate((("D4", "F#4", "A4", "D5"), ("E4", "A4", "C#5", "E5"), ("F#4", "A4", "D5", "F#5"))):
        mix.lay(room(s.harp(names, gap=0.13), 1.6, wet=0.35), at("climb", 1.15 * k), 0.24, pan=-0.2 + 0.2 * k, name="climbing")
    mix.lay(s.strings(("D2", "A2", "D3", "E3", "A3"), at("loft") - at("climb") + 1.0, attack=2.5, release=1.5, seed=5), at("climb"), 0.13, name="higher")
    mix.lay(s.creak(1.1), at("plank", -0.3), 0.3, pan=0.2, name="the bridge")
    mix.lay(s.clack(), at("plank"), 0.42, pan=0.2, name="a plank falls")

    # ---- the loft: the warmest room in the film, and the choice
    mix.lay(s.strings(("D3", "A3", "D4", "E4", "F#4"), at("crack") - at("loft"), attack=2.5, release=0.25, seed=6), at("loft"), 0.12, name="the loft")
    mix.lay(room(s.celesta(note("A5"), 3.0, soft=0.5) + s.celesta(note("E6"), 3.0, soft=0.25), 3.0, wet=0.55), at("seed"), 0.2, pan=0.1, name="the seed")
    mix.lay(s.rumble(1.2, seed=7), at("mouth"), 0.4, name="tummy, at the last")
    mix.lay(s.heart(beats=int((at("hug") - at("mouth")) / 0.95) + 1, every=0.95), at("mouth", 0.4), 0.33, name="his heart")
    mix.lay(s.strings(("A2", "D3", "E3", "A3"), at("hug") - at("close") + 0.6, attack=0.6, release=0.6, seed=7), at("close"), 0.13, name="held")
    mix.lay(s.tune(s.HOME, gap=0.7, soft=1.0), at("hug"), 0.42, name="home")
    mix.lay(s.strings(("D2", "A2", "F#3", "D4", "A4"), at("crack") - at("hug"), attack=1.2, release=0.2, seed=8), at("hug"), 0.17, name="kept")
    mix.lay(s.tap(), at("hug", 0.25), 0.2, name="cheek to glass")

    # ---- the turn: the dome bursts, and the music with it
    mix.lay(s.shatter(), at("crack"), 0.85, pan=0.3, name="the pane bursts")
    mix.lay(low(thud(1.4, 38.0, drop=0.7), 200), at("crack"), 0.7, name="the boom")
    for k, when in enumerate((0.35, 0.7, 1.15)):
        mix.lay(s.flutter(seed=23 + k), at("crack", when), 0.28, pan=0.4 - 0.3 * k, name="paper torn away")
    air = s.roar(at("vacuum") - at("crack"), grows=False)              # it bursts: no build-up
    loud, dull = _split(air, at("seal") - at("crack"))
    mix.lay(loud, at("crack"), 1.1, name="the air going")
    mix.lay(s.muffled(dull), at("seal"), 0.6, name="the air going, through the helmet")
    alarm = s.alarm(at("vacuum") - at("alarm"))
    loud, dull = _split(alarm, at("seal") - at("alarm"))
    mix.lay(loud, at("alarm"), 0.5, name="the alarm")
    mix.lay(s.muffled(dull, 700.0), at("seal"), 0.4, name="the alarm, through the helmet")

    # ---- the helmet: his own breath, his own heart, a small machine that wakes
    mix.lay(s.squeak(), at("squeeze"), 0.4, name="ears into the helmet")
    mix.lay(s.pop(), at("seal"), 0.5, name="it seats")
    mix.lay(s.latch(), at("seal", 0.12), 0.35, name="the collar")
    mix.lay(s.chirp(), at("seal", 0.45), 0.4, name="the readout wakes")
    mix.lay(shaped(s.breathing(end - at("seal") - 0.3, every=2.2), 0.4, release=1.0), at("seal", 0.3), 0.32, name="breath")
    mix.lay(s.heart(beats=int((at("earth") - at("seal")) / 0.72), every=0.72), at("seal", 0.5), 0.26, name="his heart, quick")
    mix.lay(s.muffled(s.pat()), at("button"), 0.8, name="the button")
    mix.lay(s.muffled(s.grind(1.6, seed=31), 600.0), at("iris"), 0.5, name="the iris")
    mix.lay(s.muffled(shaped(s.roar(at("vacuum") - at("iris") + 0.05, seed=21, grows=False), 0.0, release=0.05)), at("iris", 0.2), 0.7, name="the last of the air")

    # ---- outside: nothing but what is inside the helmet, until the Earth
    mix.lay(s.thump(), at("land"), 0.42, name="he lands")
    mix.lay(s.earth(end - at("earth") + 0.5, attack=3.2, release=3.0), at("earth"), 0.46, name="the Earth")
    mix.lay(s.heart(beats=int((at("leaps") - at("earth")) / 1.05) + 1, every=1.05), at("earth", 0.6), 0.2, name="his heart, slower")
    mix.lay(s.tune(s.THEME, gap=0.75, soft=1.0), at("earth", 1.6), 0.36, pan=-0.1, name="the lantern's tune, outside")
    when = at("beacon")
    while when < end - 0.5:
        mix.lay(s.ping(), when, 0.18, pan=0.45, name="the beacon")
        when += 1.5
    mix.lay(s.muffled(s.tap(), 1800.0), at("home"), 0.35, name="a pat for the seed")
    for k in range(3):
        mix.lay(s.thump(0.5, 48.0), at("leaps", 0.35 + 2.1 * k), 0.32, name="a leap")
    mix.lay(room(_harp_rising(), 2.4, wet=0.4), at("leaps"), 0.22, pan=0.2, name="away")
    mix.lay(s.swoosh(), at("title", -0.6), 0.5, name="the title")
    mix.lay(s.tune(s.HOME, gap=0.8, seconds=3.4, soft=1.0), at("title"), 0.42, name="home, at last")
    return mix


def _steps(mix, start, stop, every=0.32, heavy=1.0, gain=0.25):
    """His waddle's steps, one every `every` seconds from `start` to `stop`, a little to the
    left and the right in turn."""
    k, when = 0, start + 0.12
    while when < stop:
        mix.lay(s.step(seed=k, heavy=heavy), when, gain, pan=0.12 if k % 2 else -0.12, name="step")
        k, when = k + 1, when + every


def _split(sound, seconds):
    """A sound in two: up to `seconds`, and the rest, each faded where it was cut."""
    cut = max(1, min(len(sound) - 1, int(round(seconds * 48000))))
    first, rest = sound[:cut], sound[cut:]
    return shaped(first, 0.0, release=0.05), shaped(rest, 0.05)


def _harp_rising():
    """The leaps away: a harp running up, and up."""
    return s.harp(("D4", "F#4", "A4", "D5", "F#5", "A5", "D6"), gap=0.14, seconds=1.8)
