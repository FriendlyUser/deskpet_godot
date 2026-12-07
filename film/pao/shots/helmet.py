"""Pao runs in under the helmet, pulls it down one-pawed, wriggles and hops it on, breathes, slaps the airlock's button, braces as the last air rushes up and out, and in the silence steps up towards the stars.

S09. Wide and low, from the deck's far corner back past the locker, looking across the deck and
up, the whole iris over him: Pao under the helmet, which hangs in a ring bracket in the mouth of
Airlock 00 just over his head, PAO stencilled on its collar towards us and a small cyan lamp
blinking on the bracket; the iris over him and to the right; between them, a big yellow button
on a post, glowing, on the plate inside the yellow ring; beyond, hung under the hatch's ring to
the right of the helmet, a gauge: DOME AIR 06. The keepers' drawing is on the locker's side, to
the left of the helmet.

He comes in from our right, where S07 sent him, the seed clamped to his chest in both arms,
braking hard, and his feet come down under the helmet as he turns to us, panting, his ears back.
Settled, his eyes go to the drawing, and up from it to the helmet and his name. His free paw
goes up to the pull tab on its rim and tugs, twice, leaning back one-armed, eyes screwed up
(05). It gives, drops and jams on his ears, crooked; he wriggles his head, his free arm
paddling, crouches, hops, and it pops down, and his ears spring up inside the glass. The latches
snap shut, the cyan readout flickers on and lights his face from under it (04), and he takes one
enormous breath, that fogs the glass and clears, and blinks slowly. He looks down at the seed,
hugs it tighter, turns to the post and walks two steps to it, squaring up to us again as he
goes, his free paw swinging out and up at his side and held there a moment; it comes down flat
on the button, which throbs as it waits, flares white and goes out. The iris winds open and he
looks up into it, startled; the last air rushes past him and up and out, dust and all; he screws
his eyes shut, gasping, chin tucked, ears blown back, and braces, both arms round the seed, as
the gauge runs down to 00 and goes dark, and the lantern's glow from the room below goes out.
Then nothing moves but the red light; frost creeps over the blades, and there are stars through
the iris. A beat into the silence his eyes open, wide, on them. His breath comes back; he lifts
a foot and steps up, and the step does not come down: he hangs a beat on it, his eyes going down
for the deck, and then floats slowly up towards the iris, leaning after his foot. The camera
does not move: the whole iris is over him, shut as he slaps the button and winding open as the
S01 lid did, and his feet are on the deck at the bottom of the frame for the step that does not
come down; he rises into a held frame.

Cheats, as a cinema cheats. The iris's blades are set a third of a metre higher up its throat
than the hatch has them, so that the helmet can hang over his head inside its mouth (the deck is
too low under the hatch for a helmet over a panda). His paw cannot reach over his head, so the
helmet has a pull tab, hanging from its rim to where his paw does reach; it winds back into the
collar once the helmet is on. The gauge is the shot's own, hung under the hatch's ring where the
camera sees it past the iris and clear of his helmet, and made big enough to read. The deck is
too small to stand back far enough for the 35 mm the story asks for: the lens is a 21, from back
past the locker, beyond the deck's corner, kept low so that the whole iris and his feet are in
the frame at once. For this shot the helmet stencilled on the locker's side is a dull grey, its
EVA is taken off (it read as a name, and his is on the helmet), and the hatch's letters are a
worn grey, so that the brightest things in the frame are his helmet and his face; and the whole
picture is a little brighter than the loft's own red, which was murk. A soft red fill, the
colour of the room's red thrown back, comes from our side, so that his face reads in the dark.
The button is no higher than his paw, at his side, as far out as his short arm reaches: the
helmet's collar sits on his shoulders, so his arm cannot go up past it, and a button higher up
would be hidden by the collar. A red light from beyond the post, as from the alarm, edges his
black arm against the dark as he slaps. From this low camera the visor's lower rim is seen
across his mouth, so here the readout's bars are further out to either side, under his cheeks,
and its words a little lower: bars under his mouth look like bared teeth. Its light comes from
higher up the glass than the readout, at his mouth, and the red fill gives way to it as it
wakes: from under the glass, as it is, it would light only his chin, which the collar hides from
down here. The bracket's clamp comes further round the collar than a clamp need, across its
front on our left, so that its lamp is seen from here and not hidden behind the collar or the
locker. His paw covers the button as it flares, so the flash comes from its rim on our side.
Puffs of the rushing mist that pass close in front of the lens, back here, are left out.
"""
import math

import numpy as np

from kit import acting, fx
from kit.panda import mf

from .. import moves, props, world
from ..sets import loft

FRAMES = 165
SET = "loft"
CUES = {"sees": 0.250, "tug": 0.500, "jam": 1.167, "hop": 1.750, "pop": 2.000, "latch1": 2.167, "latch2": 2.333, "readout": 2.417, "turns": 3.333, "slap": 4.167, "silence": 5.208, "breath": 5.708, "step": 5.833}
STILLS = (0.0, 0.42, 0.95, 1.15, 1.4, 1.9, 2.1, 2.42, 2.96, 3.55, 4.04, 4.17, 4.33, 4.6, 5.0, 5.38, 5.67, 6.3, 6.8)

DZ = loft.DZ
ALARM = 2.875                                # how long the alarm has been on as the shot begins: since S07 f156
BURST = 3.125                                # and how long since the pane burst: since S07 f150

# ---------------------------------------------------------------- where everything is

HOME = (0.345, 0.29, DZ)                     # where he stands, under the helmet, between the locker and the middle of the iris
HOME_HEADING = -125.0                        # facing the camera: the drawing is on his left
WALK_HEADING = -105.0                        # turned to the post, as he walks to it
SLAP_HEADING = -118.0                        # and squared up to us again as he plants his feet and slaps it: his face towards us, and the slap out at his side
STOP = (0.1035, 0.355, DZ)                   # two steps on, where he slaps the button and braces
POST = (-0.266, -0.076)                      # the post with the big button, on the plate inside the yellow ring, at his free paw's side as he stops: as far as his arm reaches
BUTTON = DZ + 0.45                           # how high the top of the button is: at his paw's height, and well under his collar, so that the slap is seen
HUNG = (0.36, 0.31, DZ + 1.55)               # the middle of the helmet's bubble as it hangs in its bracket, just over his head
HUNG_HEADING = -130.3                        # the way it faces: its visor and PAO towards the camera
CHIN = 2.0                                   # how strongly the readout lights his face (watts): props.visor's own is for sunlight; this one must tell in the room's red, and not burn white
CHIN_AT = (0.0, -0.41, -0.13)                # and from where, in the helmet's terms: up at his mouth, just inside the glass, so that it falls on his muzzle and cheeks, which we see, and not only on his chin, which the collar hides from down here
READOUT_GLOWS = 2.2                          # and how strongly the readout itself glows: props.visor's is for sunlight, and here burns white
FILL = (18.0, 11.0)                          # how strong the fill on his face is (watts): until the readout wakes, and after, when its cyan lights his face from under it and the red must give way to it
RAISE = 0.33                                 # how much higher up the throat the iris's blades are, for this shot (see the cheats)
GAUGE = (0.2, -1.3, 3.72)                    # the middle of the gauge's face, hung under the hatch's ring beyond the iris: to its right as we see it, clear of his helmet
GAUGE_SIZE = 1.7                             # and how much bigger than it was made at first: big enough that its 01 and 00 read on a phone
NOTE = loft.PLACES["note"]                   # the keepers' drawing on the locker: where his eyes are at the start

# The pull tab: from a point on the helmet's rim, on the side of his free paw (in the helmet's
# own terms: x to its right, -y forwards, z up from the middle of the bubble), and how long it
# is: it hangs to where his paw reaches, beside his head.
TAB_AT = (0.398, -0.07, -0.31)
TAB_LONG = 0.2

# His arms, as panda.mf.arm takes them (raised, forward, across, bent, rolled). The far arm
# clamps the seed to his chest all through, as in S11; the near one is free.
HUG = props.ARMS["chest"]["arm_l"]
CHEST = props.ARMS["chest"]["arm_r"]
HANG = (4.0, 0.0, 0.0, 6.0, 0.0)             # hanging by his side
UP = (128.0, 0.0, 0.0, 12.0, 0.0)            # up and out beside his head, where we see it: his paw 0.3 m out, 0.96 m up
TUG = (128.0, -20.0, 0.0, 22.0, 0.0)         # pulling down on the tab, leant back: his paw 0.38 m out, under the tab
WAVE = (20.0, -8.0, 0.0, 14.0, 0.0)          # a little out from his side and down, for balance, as he wriggles: close to him and short, a paw, not a blade held out (and not forwards: from down here a paw coming towards us rises in the frame, and the arm reads as held straight out)
DROPPED = (10.0, -12.0, 0.0, 10.0, 0.0)      # where it has come down to as the helmet jams, in the two frames the helmet falls: by his side, before it goes out for balance
WIND = (72.0, -8.0, 0.0, 26.0, 42.0)         # swung out to his side and up, to slap: under the collar's edge, which sits on his shoulders, and clear of the glass; turned, so that his paw droops from it, a paw and not a fin
COCK = (80.0, -14.0, 0.0, 30.0, 60.0)        # and drawn a little further up and back, held for a moment before it comes down: out at his side, where it is seen against the deck, not behind him
SLAP = (39.0, 5.0, 0.0, 10.0, 0.0)           # flat down on the button, at his side: found for his pose as it lands
LIFT = (28.0, -10.0, 0.0, 12.0, 0.0)         # and off it, down and back, before it goes to the seed (lifted up and out, lit by the button's flash, it was a pale blade held out)
SQUEEZE = (-26.9, 66.5, 31.0, 18.0, 0.0)     # the far arm, hugging the seed tighter
HOP = (0.06, 0.22)                           # how high his little hop goes (metres), and how long he crouches for it (seconds): long enough to be seen
SWAY = (6.0, 2.0)                            # how far he sways away from the post as he winds up, and into it as he slaps (degrees)
BUTTON_GLOWS = (2.0, 14.0)                   # how strongly the button glows as it waits, and as it flares when it is slapped
FLARE = (3.0 / 24.0, 0.25, 45.0)             # the flare: held full for three frames, then dying away over a quarter of a second; and how strong the flash is that it throws out from under his paw, on it, on him and on the deck round the post (watts)
KICK = 320.0                                 # how strong the red light is that picks out his black paw against the dark as he slaps (watts)


def _ways(heading):
    """Which way he faces, and which way is to his free paw's side, as unit vectors in the set."""
    f = math.radians(heading - 90.0)
    return np.array([math.cos(f), math.sin(f), 0.0]), np.array([-math.sin(f), math.cos(f), 0.0])


def _from(at, heading, x, y, z):
    """A place given in his own terms (x to his free paw's side, -y forwards, z up from his
    feet), in the set's."""
    ahead, side = _ways(heading)
    return np.asarray(at, float) + x * side - y * ahead + np.array([0.0, 0.0, z])


# ---------------------------------------------------------------- when

ARRIVE = 0.34                                # the last step of his scramble up here (S07 cuts on it): he brakes to a stop under the helmet by f8
COMES = (0.56, -165.0)                       # how far that step brings him (metres: two and a half of his steps) and which way: in from our right, as S07 sent him, and a little towards us
SEES = CUES["sees"]                          # and once he has stopped, his eyes go to the drawing (f6)
JAM = CUES["jam"]
LETGO = JAM - 2.0 / 24.0                     # the tab gives: the helmet falls for two frames, and jams
POP = CUES["pop"]
WALK = 3.833                                 # he starts for the post (f92)
SLAP_AT = CUES["slap"]
WINDUP = SLAP_AT - 0.5                       # his paw leaves his side as his eyes find the button (f88)
WINDS = SLAP_AT - 0.32                       # and swings out and up to slap (f92)
COCKED = (SLAP_AT - 0.23, SLAP_AT - 0.06)    # and is held there, drawn back, his head turned to the button, before it comes down (f94.5 to f98.5)
OPENS = SLAP_AT + 0.08                       # the iris starts to wind open
OPEN_FOR = 0.75
BLAST = OPENS + 0.2                          # the last air reaches him, rushing up past him: he shuts his eyes and braces
SILENCE = CUES["silence"]
EYES_OPEN = SILENCE + 0.15                   # a beat into the silence, his eyes open on it
STEP = CUES["step"]


def _on(t):
    """How far the helmet is on (props.wear's `on`), or None while it is in its bracket. It
    sticks on his ears from the jam, is worked from side to side as he wriggles, nearly done by
    his crouch; pops down on the cue, two frames to 0.9, and has seated with its bounce by f54."""
    if t < LETGO:
        return None
    if t < JAM:
        return 0.5
    if t < POP:
        return 0.5 + 0.17 * fx.smooth(t, JAM + 0.06, CUES["hop"] - JAM - 0.06) + 0.05 * fx.smooth(t, CUES["hop"], POP - CUES["hop"])
    if t < POP + 2.0 / 24.0:
        return 0.72 + 0.18 * (t - POP) / (2.0 / 24.0)
    return min(1.0, 0.9 + 0.1 * (t - POP - 2.0 / 24.0) / (4.0 / 24.0))


def _pulls(t):
    """How hard he is pulling the tab down, 0 to 1: two tugs, the second harder."""
    return 0.45 * mf.bump(t, 0.68, 0.30) + 1.0 * fx.smooth(t, 0.86, 0.22) * (1.0 - fx.smooth(t, LETGO, 0.02))


def _place(t):
    """Where he is and which way he faces; and his waddle as he walks, or his hop as he steps
    up, to go into his pose."""
    more = {}
    if t < WALK:
        at, heading, more = _arrive(t) if t < ARRIVE + 0.3 else (HOME, HOME_HEADING, more)
        heading = moves.turned(heading, WALK_HEADING, fx.smooth(t, CUES["turns"] + 0.18, 0.32))
        return at, heading, more
    walked = moves.walk([HOME[:2], STOP[:2]], t, starts=WALK, speed=1.15, eases=0.12)
    walked.pop("far")
    walked.pop("walking")
    at, heading = walked.pop("at"), walked.pop("heading")
    # The waddle stops mid-stride: once there, his feet come down flat, one before the other,
    # braced, and his body square.
    stand = fx.smooth(t, ARRIVES, 0.3)
    for key, value in STANCE.items():
        walked[key] = mf.mix(walked[key], value, stand) if isinstance(value, tuple) else fx.mix(walked.get(key, 0.0), value, stand)
    # Over his two steps he squares up to us again, to slap the button at his side: turned by the
    # time his feet are down, so that his paw stays where it lands.
    heading = moves.turned(WALK_HEADING, SLAP_HEADING, fx.smooth(t, WALK + 0.05, 0.3))
    if t < STEP:
        return (at[0], at[1], DZ), heading, walked
    # He lifts a foot and steps, and does not come down: he goes up off the deck, slowly.
    step, far, up = _step(t)
    walked.update(step)
    heading = SLAP_HEADING - 12.0 * fx.smooth(t, STEP, 0.6)
    ahead, _ = _ways(heading)
    return (STOP[0] + far * ahead[0], STOP[1] + far * ahead[1], DZ + up), heading, walked


def _arrive(t):
    """The last of his scramble up here (f0-f8): in from our right, the seed clamped to his
    chest, as fast as he ran out of S07 and braking hard; his feet come down under the helmet,
    planted, as he turns to us. Where he is, which way he faces, and his waddle, settling."""
    far, way = COMES
    u = min(1.0, max(0.0, t / ARRIVE))
    gone = far * (1.0 - (1.0 - u) ** 2)
    ahead, _ = _ways(way)
    at = (HOME[0] - ahead[0] * (far - gone), HOME[1] - ahead[1] * (far - gone), DZ)
    walked = acting.blend(acting.waddle(gone * moves.UNIT), {}, fx.smooth(t, ARRIVE - 0.1, 0.22))
    return at, moves.turned(way, HOME_HEADING, fx.smooth(t, ARRIVE - 0.14, 0.3)), walked


ARRIVES = 4.15                               # when his two steps have brought him to the post
STANCE = dict(foot_l=(0.0, 0.0, -14.0, 0.0, -5.0), foot_r=(0.0, 0.0, 14.0, 0.0, -5.0), rock=0.0, twist=0.0, head_tilt=0.0)
FLOAT = 0.45                                 # how high the step takes him, at its top: at the cut
RISES = STEP + 0.4                           # when he starts to rise: his foot has lifted, and does not come down (f150)


def _step(t):
    """The step that does not come down: his near foot lifts and reaches forwards, he leans into
    it and his far foot pushes off; and then he rises, slowly, as the Moon lets him, the foot
    still reaching for a floor it does not find. Gives what to merge into his pose, how far
    forwards he has gone and how high he is off the deck (metres)."""
    lift = fx.smooth(t, STEP, 0.3)
    out = dict(foot_r=mf.mix(STANCE["foot_r"], (0.0, 14.0, 24.0, 12.0, -5.0), lift), tip=4.0 * lift, crouch=5.0 * mf.bump(t, STEP + 0.12, 0.3))
    push = t - RISES
    up = 0.0
    if push > 0.0:
        # He hangs a beat on the lifted foot, and his eyes go down for the deck; only then does
        # he rise, slowly at first, and comes to the top of his rise as we cut.
        up = FLOAT * fx.smooth(t, RISES, FRAMES / 24.0 - RISES)
        trail = fx.smooth(push, 0.0, 0.3)
        out["foot_l"] = mf.mix(STANCE["foot_l"], (0.0, 4.0, -20.0, -14.0, -5.0), trail)   # left behind, its toes pointing down
        out["squash"] = -0.04 * math.exp(-push / 0.25)                                     # drawn out as he leaves the deck
        out["tip"] += 6.0 * fx.smooth(push, 0.1, 0.5)                                      # and leaning after the foot, to see where the deck went
    return out, 0.14 * fx.smooth(t, STEP + 0.2, 1.0), up


# ---------------------------------------------------------------- his pose

def _paw(t):
    """His free arm. Each move eases in and out but the slap itself, which only speeds up, all
    the way down, and stops dead on the button."""
    # (As the tab gives, his paw comes down with it, in the two frames the helmet falls, to his
    # side, and goes out from there for balance: it is not seen held out straight.)
    keys = [(0.00, CHEST), (0.40, CHEST), (0.66, UP), (0.70, mf.mix(UP, TUG, 0.4)), (0.82, UP), (0.90, TUG), (LETGO, TUG),
            (JAM, DROPPED), (JAM + 0.2, WAVE), (CUES["hop"], WAVE), (POP + 0.3, HANG),
            (WINDUP, HANG), (WINDS, WIND), (COCKED[0], COCK), (COCKED[1], COCK), (SLAP_AT, SLAP), (SLAP_AT + 0.15, SLAP),
            (SLAP_AT + 0.25, LIFT), (SLAP_AT + 0.4, CHEST), (FRAMES / 24.0, CHEST)]
    arm = keys[-1][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            u = min(1.0, max(0.0, (t - a) / max(b - a, 1e-6)))
            arm = mf.mix(p, q, u * u if q is SLAP and p is COCK else u * u * (3.0 - 2.0 * u))
            break
    # Out at his side as he wriggles, it is never still: it paddles for his balance, against his
    # head's working.
    paddle = fx.smooth(t, JAM + 0.1, 0.15) * (1.0 - fx.smooth(t, CUES["hop"] - 0.1, 0.15))
    if paddle > 0.0:
        w = 2.0 * math.pi * 2.6 * (t - JAM)
        arm = (arm[0] + 7.0 * paddle * math.sin(w), arm[1] + 6.0 * paddle * math.sin(w + 1.3), arm[2], arm[3] + 6.0 * paddle * (0.5 + 0.5 * math.sin(w + 2.0)), arm[4])
    return arm


def _seen(pose, target, head):
    """His head's turn and nod and his eyes' look, for looking at a place, as numbers to blend."""
    out = moves.look_at(dict(pose, head_yaw=0.0, head_nod=0.0), target, head=head)
    return np.array([out["head_yaw"], out["head_nod"], out["look"][0], out["look"][1]])


def act(t):
    at, heading, more = _place(t)
    pose = dict(moves.alive(t, seed=9), at=at, heading=heading)
    pose.update(more)
    pose["arm_l"] = mf.mix(HUG, SQUEEZE, mf.bump(t, CUES["turns"] + 0.05, 0.55) + fx.smooth(t, SLAP_AT + 0.1, 0.3) * (1.0 - fx.smooth(t, CUES["breath"], 0.8)))
    pose["arm_r"] = _paw(t)

    # Where he looks: ahead, as he comes in; at the drawing, once he has stopped; up to the
    # helmet and his name on it; ahead, as it pops on; down at the readout as it wakes, his eyes
    # more than his head, and ahead again for the breath; at the seed; at the button, his eyes
    # more than his head, so that his face stays towards us, and then his head too, as he winds
    # up to slap it; and up through the iris as it opens, at the stars, straight up: his eyes do
    # most of that too. Then, as his step does not come down, down at the deck where it should
    # have landed, and stays there as he rises. His eyes go first each time, and his head after.
    # (Each: where, when, how long, and how much is his head's.)
    name = tuple(_from(HUNG, HUNG_HEADING, 0.0, -0.41, -0.27))
    ahead = tuple(_from(at, heading, 0.0, -1.5, 0.75))
    readout = tuple(_from(at, heading, 0.0, -0.9, 0.35))
    seed = tuple(_from(at, heading, 0.0, -0.34, 0.45))
    button = (POST[0], POST[1], BUTTON)
    sky = tuple(_from(at, heading, 0.0, -0.5, loft.SPACE - DZ))
    deck = tuple(_from((at[0], at[1], DZ), heading, 0.0, -1.0, 0.0))
    looks = [(ahead, 0.0, 0.0, 0.55), (NOTE, SEES, 0.2, 0.55), (name, SEES + 0.21, 0.35, 0.55), (ahead, POP - 0.05, 0.3, 0.55), (readout, CUES["readout"] - 0.04, 0.2, 0.3),
             (ahead, CUES["readout"] + 0.3, 0.3, 0.55), (seed, CUES["turns"], 0.35, 0.55), (button, CUES["turns"] + 0.35, 0.3, 0.25),
             (button, COCKED[0] - 0.1, 0.2, 0.6), (sky, OPENS - 0.02, 0.35, 0.1), (deck, STEP + 0.35, 0.4, 0.3)]
    where = _seen(pose, looks[0][0], looks[0][3])
    for target, when, takes, share in looks[1:]:
        there = _seen(pose, target, share)
        eyes, head = fx.smooth(t, when, takes * 0.35), fx.smooth(t, when + takes * 0.2, takes * 0.8)
        where = where + (there - where) * np.array([head, head, eyes, eyes])
    pose.update(head_yaw=float(where[0]), head_nod=float(where[1]), look=(float(where[2]), float(where[3])))

    # His body: he leans back as he tugs; crouches to hop; swells with the breath; bows over the
    # seed as he hugs it; braces as the air goes, crouched and leaning back from the pull.
    pulls = _pulls(t)
    pose["tip"] = pose.get("tip", 0.0) - 9.0 * pulls
    pose["lean"] = pose.get("lean", 0.0) + 5.0 * fx.smooth(t, 0.5, 0.2) * (1.0 - fx.smooth(t, LETGO, 0.1))
    pose["squash"] = pose.get("squash", 0.0) - 0.05 * fx.smooth(t, 0.55, 0.15) * (1.0 - fx.smooth(t, LETGO, 0.08))
    # (He braces as the rush reaches him; holds it, quite still, through the silence, and lets it
    # go as his breath comes back and he steps.)
    brace = fx.smooth(t, BLAST - 0.1, 0.3) * (1.0 - fx.smooth(t, CUES["breath"], STEP + 0.2 - CUES["breath"]))
    pose["crouch"] = pose.get("crouch", 0.0) + 12.0 * brace
    pose["tip"] = pose.get("tip", 0.0) - 7.0 * brace
    pose["bow"] = pose.get("bow", 0.0) + 6.0 * mf.bump(t, CUES["turns"] + 0.05, 0.55)
    # The slap: he sways away from the post as he winds up, and into it as his paw comes down;
    # it lands with a jolt that goes through him, and his head and body dip with it.
    away = fx.smooth(t, WINDUP, COCKED[0] - WINDUP) * (1.0 - fx.smooth(t, COCKED[1], SLAP_AT - COCKED[1]))
    into = fx.smooth(t, COCKED[1], SLAP_AT - COCKED[1]) * (1.0 - fx.smooth(t, SLAP_AT + 0.15, 0.3))
    pose["sway"] = pose.get("sway", 0.0) - SWAY[0] * away + SWAY[1] * into
    jolt = mf.bump(t, SLAP_AT, 0.2)
    pose["crouch"] += 4.0 * jolt
    pose["squash"] = pose.get("squash", 0.0) + 0.02 * jolt
    pose["head_nod"] += 5.0 * jolt
    # Coming in: leant into his run, he brakes; his weight goes on over his planted feet and
    # comes back, and he sinks into his knees. He pants, fast, until his eyes find the drawing.
    pant = 1.0 - fx.smooth(t, SEES, 0.4)
    pose["tip"] += 7.0 * (1.0 - fx.smooth(t, 0.05, 0.25)) + 6.0 * mf.settle(t, ARRIVE - 0.06, 2.0, 6.0)
    pose["crouch"] += 7.0 * mf.bump(t, ARRIVE - 0.12, 0.34)
    pose["breath"] = fx.mix(pose["breath"], 0.5 + 0.5 * math.sin(2.0 * math.pi * t / 0.36), pant)

    # The crouch and the little hop that pops the helmet down: it seats as he springs up, the
    # helmet left behind by him for a moment, and he comes down slowly, as the Moon lets him, just
    # before the readout wakes.
    hop = moves.hop(t - CUES["hop"], high=HOP[0], gather=HOP[1])
    if "y" in hop or t < CUES["hop"] + 1.0:
        for key in ("crouch", "squash", "bow"):
            pose[key] = pose.get(key, 0.0) + hop.get(key, 0.0)
        for key in ("y", "foot_l", "foot_r"):
            if key in hop:
                pose[key] = hop[key]

    # The breath: in, and the shoulders rise; out, and the glass fogs.
    big = mf.bump(t, 2.5, 0.85)
    pose["breath"] = max(pose["breath"], fx.smooth(t, 2.5, 0.35) * (1.0 - fx.smooth(t, 2.85, 0.45)))
    pose["squash"] -= 0.025 * big

    # His face.
    tugging = fx.smooth(t, 0.6, 0.12) * (1.0 - fx.smooth(t, LETGO, 0.04))
    # (As his step does not come down, the awe gives way to wonder: his mouth half closes, and his
    # eyes go wide at the deck going away under him.)
    floats = fx.smooth(t, STEP + 0.4, 0.4)
    wonder = fx.smooth(t, SEES - 0.04, 0.12) * (1.0 - fx.smooth(t, 0.45, 0.2)) + fx.smooth(t, POP + 0.1, 0.2) * (1.0 - fx.smooth(t, CUES["turns"], 0.3)) + 0.7 * floats
    # Set on the post as he goes to it, but with his eyes open: narrowed, over the curl of his
    # shut mouth, they read as a smirk.
    resolve = 0.3 * fx.smooth(t, CUES["turns"] + 0.2, 0.3) * (1.0 - fx.smooth(t, OPENS, 0.15))
    # The iris opens over him and he looks up into it, eyes wide, for a moment; then the air hits
    # him and he screws them shut, mouth open, gasping against it, and braces. He holds it, quite
    # still, into the silence; a beat into it his eyes open, wide, on the stars.
    startled = fx.smooth(t, OPENS, 0.08) * (1.0 - fx.smooth(t, BLAST, 0.12))
    bracing = fx.smooth(t, BLAST, 0.12) * (1.0 - fx.smooth(t, EYES_OPEN, 0.3))
    awe = fx.smooth(t, EYES_OPEN + 0.05, 0.4) * (1.0 - 0.6 * floats)
    if SILENCE <= t < STEP + 0.5:                                       # and no blinks: in the silence nothing moves, and then his eyes are on the stars
        pose["eyes"] = mf.lids(0.0, 0.0)
    pose = moves.face(pose, "scared", 0.4 * pant)                       # still wide-eyed from the scramble as he comes in
    pose = moves.face(pose, "resolve", 0.6 * fx.smooth(t, 0.4, 0.2) * (1.0 - tugging) * (1.0 - fx.smooth(t, OPENS, 0.1)))
    pose = moves.face(pose, "wonder", min(1.0, wonder))
    pose = moves.face(pose, "effort", tugging)
    pose = moves.face(pose, "resolve", resolve)
    pose = moves.face(pose, "scared", 0.7 * startled)
    pose = moves.face(pose, "effort", bracing)
    pose = moves.face(pose, "awe", awe)
    pose["mouth"] = max(pose["mouth"], 0.2 * bracing, 0.07 * resolve / 0.3)    # effort's mouth is shut, and so is resolve's: his own curl, a smile; open a little, he is intent
    pose["head_nod"] += 8.0 * bracing                                   # his chin tucked in against it: and his face towards us, low as we are
    # Panting as he comes in, his mouth open, and his ears still back from the scramble: they
    # come up as his eyes find the drawing.
    pose["mouth"] = max(pose["mouth"], 0.3 * pant * (0.75 + 0.25 * math.sin(2.0 * math.pi * t / 0.36)))
    back = 14.0 * (1.0 - fx.smooth(t, SEES, 0.45))
    if back > 0.0:
        pose["ears"] = tuple((o + 0.4 * back, b + back) for o, b in pose["ears"])
    # His ears: blown back by the rush, and fluttering in it; still once the air has gone, and
    # coming up again only as his eyes open.
    blown = fx.smooth(t, BLAST - 0.04, 0.12) * (1.0 - fx.smooth(t, EYES_OPEN, 0.5))
    if blown > 0.0:
        flap = 6.0 * fx.noise(t, 31, 7.0) * (1.0 - fx.smooth(t, SILENCE - 0.06, 0.08))
        pose["ears"] = tuple((o, b + blown * (14.0 + flap)) for o, b in pose["ears"])
    # A slow blink after the breath.
    lid = mf.bump(t, 2.95, 0.4) ** 0.5
    (lu, ll), (ru, rl) = pose["eyes"]
    pose["eyes"] = ((max(lu, lid), ll), (max(ru, lid), rl))
    if SILENCE <= t < CUES["breath"]:                                   # still: no breath, no rock
        pose["breath"], pose["rock"] = 0.5, 0.0

    on = _on(t)
    if on is not None:
        pose = props.squeeze(on, pose)
    return pose


# ---------------------------------------------------------------- the camera

CAM_AT, CAM_LOOK, LENS = (-2.05, 1.7, 2.6), (0.22, -0.05, 3.53), 21.0


def camera(t):
    # Still, all through: from the deck's far corner, back past the locker, low and tilted up, so
    # that the whole iris is over him (as S01's lid was over him), shut as he slaps the button
    # and winding open over him; and his feet are on the deck at the bottom of the frame, for the
    # step that does not come down. He floats up into a held frame.
    return dict(at=CAM_AT, look=CAM_LOOK, lens=LENS)


# ---------------------------------------------------------------- the dress

def _bracket(stage):
    """The ring bracket the helmet hangs in: a clamp round the back of its collar, on an arm up
    to the hatch's ring, and a small cyan lamp on the clamp's end, that blinks."""
    import bpy
    steel = bpy.data.materials["hatch_steel"]
    put = _hung_matrix(0.0)
    # The clamp comes round the collar's side on our left and a little across its front: so that
    # it, and the lamp on its end, are seen from down here, and not hidden behind the collar or
    # the locker's edge.
    ring = [(put @ np.r_[0.45 * math.sin(a), 0.45 * math.cos(a), -0.27, 1.0])[:3] for a in np.radians(np.linspace(-LAMP_ROUND + 5.0, 70.0, 23))]
    stage.shape("helmet_bracket_ring", *props._tube(ring, 0.018, 8), material=steel)
    back = (put @ np.r_[0.0, 0.45, -0.27, 1.0])[:3]
    out = (put @ np.r_[0.0, 0.62, -0.2, 1.0])[:3]
    way = props._unit(out[:2])
    top = np.array([way[0] * 1.06, way[1] * 1.06, loft.HZ - 0.24])
    arm = props._bezier(back, out, np.array([out[0], out[1], top[2]]), top, 16)
    stage.shape("helmet_bracket_arm", *props._tube(arm, 0.022, 8), material=steel)
    a = math.radians(-LAMP_ROUND)
    lamp_at = (put @ np.r_[LAMP_OUT * math.sin(a), LAMP_OUT * math.cos(a), LAMP_Z, 1.0])[:3]    # on the clamp's end, on our left, under the collar's rim
    lamp = stage.glow("helmet_bracket_lamp", world.CYAN, 0.0, lights=False)
    a = np.linspace(0.0, 2 * math.pi, 9)[:-1]
    ball = np.vstack([lamp_at + [0.0, 0.0, 0.032], lamp_at - [0.0, 0.0, 0.032], lamp_at + 0.032 * np.c_[np.cos(a), np.sin(a), np.zeros(8)]])
    tris = [(0, 2 + i, 2 + (i + 1) % 8) for i in range(8)] + [(1, 2 + (i + 1) % 8, 2 + i) for i in range(8)]
    stage.shape("helmet_bracket_bulb", ball, np.array(tris), material=lamp)
    light = loft._unseen(stage.lamp(at=tuple(lamp_at + [0.0, 0.0, -0.06]), strength=0.0, colour=world.CYAN, size=0.03, name="HelmetBracketLight"))
    # A soft fill from our side, low, of the red the room throws about: so that his face reads.
    # Not seen in the visor: there it would be a white square over his eyes.
    loft._unseen(stage.panel(at=(-1.0, 1.45, 3.1), look=(HOME[0], HOME[1], DZ + 0.9), strength=FILL[0], colour="#ff9484", size=1.2, name="HelmetFill"), glints=False)
    # And a red light from beyond the post, as from the alarm's beacon there, low over the deck's
    # edge: it edges his black arm and paw in red against the dark as he slaps the button.
    loft._unseen(stage.spot(at=(0.45, -1.2, 3.45), look=(POST[0] - 0.02, POST[1] + 0.06, BUTTON + 0.2), strength=KICK, colour="#ff6a4a", cone=34.0, edge=0.5, size=0.15, name="HelmetKick"), glints=False)
    return lamp, light


LAMP_ROUND, LAMP_OUT, LAMP_Z = 155.0, 0.48, -0.29     # where the bracket's lamp is, in the helmet's terms as it hangs: how far round from its back (to our left: just in front, or the locker hides it), how far out, how high


def _hung_matrix(pulls):
    """Where the helmet is as it hangs in its bracket: a 4 x 4 matrix, tipped down on the side
    of its tab as he pulls it."""
    tab = np.array(TAB_AT[:2]) / np.linalg.norm(TAB_AT[:2])
    axis = np.cross([0.0, 0.0, 1.0], [tab[0], tab[1], 0.0])             # turning about this takes the tab's side down
    turn = np.eye(4)
    turn[:3, :3] = props._about(axis, 10.0 * pulls)
    return props._moved(*HUNG) @ props._turn(0.0, 0.0, HUNG_HEADING) @ turn


def _post(stage):
    """The post by the yellow ring, and the big button on it."""
    import bpy
    dark, yellow = bpy.data.materials["loft_dark"], bpy.data.materials["loft_yellow"]
    a = np.linspace(0.0, 2 * math.pi, 17)[:-1]

    def can(name, r, low, high, material, top=True):
        ring = np.c_[r * np.cos(a), r * np.sin(a)]
        corners = np.vstack([np.c_[ring + POST, np.full(16, low)], np.c_[ring + POST, np.full(16, high)], [[POST[0], POST[1], high]]])
        tris = [(i, (i + 1) % 16, 16 + (i + 1) % 16) for i in range(16)] + [(i, 16 + (i + 1) % 16, 16 + i) for i in range(16)]
        if top:
            tris += [(32, 16 + i, 16 + (i + 1) % 16) for i in range(16)]
        return stage.shape(name, corners, np.array(tris), material=material, flat=False)
    can("helmet_post", 0.035, DZ, BUTTON - 0.05, dark)
    can("helmet_post_foot", 0.09, DZ, DZ + 0.025, dark)
    can("helmet_post_box", 0.075, BUTTON - 0.08, BUTTON - 0.03, dark)
    can("helmet_button", 0.07, BUTTON - 0.03, BUTTON, yellow)
    # Its lit top, and the light it throws up on what comes down on it: his paw.
    flash = stage.glow("helmet_button_flash", "#fff2b0", 0.0, lights=False)
    can("helmet_button_lit", 0.064, BUTTON - 0.002, BUTTON + 0.002, flash)
    lamp = loft._unseen(stage.lamp(at=(POST[0], POST[1], BUTTON + 0.035), strength=0.0, colour="#ffd76a", size=0.05, name="HelmetButtonLight"))
    # And the flash as it is slapped, from its rim on our side: his paw covers its top, and the
    # light under the paw, and the slap would not be seen to land.
    out = props._unit(np.array(CAM_AT[:2]) - np.array(POST))
    burst = loft._unseen(stage.lamp(at=(POST[0] + 0.1 * out[0], POST[1] + 0.1 * out[1], BUTTON + 0.005), strength=0.0, colour="#fff2c8", size=0.08, name="HelmetButtonFlash"))
    return flash, lamp, burst


def _gauge(stage):
    """The gauge: a dark plate on the iron hanger, facing the camera, its words in cyan."""
    import bpy
    dark = bpy.data.materials["loft_dark"]
    face = props._unit(np.array(CAM_AT) - np.array(GAUGE))
    side = props._unit(np.cross([0.0, 0.0, 1.0], face))
    up = np.cross(face, side)
    w, h = 0.5 * GAUGE_SIZE, 0.3 * GAUGE_SIZE
    corners = [GAUGE + face * d + side * x + up * y for d in (-0.03, 0.0) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    tris = [(4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    stage.shape("helmet_gauge_plate", np.array(corners), np.array(tris), material=dark)
    # Its hanger: two rods up from its top corners to the hatch's plate.
    for x in (-0.18 * GAUGE_SIZE, 0.18 * GAUGE_SIZE):
        foot = np.asarray(GAUGE, float) - face * 0.015 + side * x + up * (h / 2)
        stage.shape("helmet_gauge_rod_%s" % ("l" if x < 0 else "r"), *props._tube([foot, (foot[0], foot[1], loft.HZ + 0.02)], 0.008, 6), material=dark)
    glow = stage.glow("helmet_gauge_glow", world.CYAN, 2.5, lights=False)
    yaw = math.degrees(math.atan2(face[1], face[0])) + 90.0
    tilt = math.degrees(math.asin(max(-1.0, min(1.0, face[2]))))
    turn = (90.0 - tilt, 0.0, yaw)
    stage.words("helmet_gauge_name", "DOME AIR", at=tuple(GAUGE + face * 0.004 + up * 0.085 * GAUGE_SIZE), size=0.065 * GAUGE_SIZE, material=glow, turn=turn, font="mono")
    stage.words("helmet_gauge_count", "06", at=tuple(GAUGE + face * 0.004 - up * 0.045 * GAUGE_SIZE), size=0.15 * GAUGE_SIZE, material=glow, turn=turn, font="mono")
    return glow


def _tab(stage, helm):
    """The pull tab: a black strap from the rim, and a yellow handle at its end."""
    import bpy
    stage.shape("helmet_tab", *props._tube([(0, 0, 0), (0, 0, -0.1)], 0.009, 6), material=bpy.data.materials["helmet_rubber"])
    stage.shape("helmet_tab_ring", *props._tube([(0, 0, 0), (0, 0, -0.1)], 0.008, 6), material=bpy.data.materials["loft_yellow"])


def _levers(stage, helm):
    """The two front latches' levers, which snap shut by themselves: white, hung on the helmet."""
    import bpy
    white = bpy.data.materials["helmet_white"]
    out = []
    for name in ("helmet_lever_l", "helmet_lever_r"):
        w, d, h = 0.035, 0.016, 0.07
        box = np.array([[x, y, z] for z in (0.0, h) for x, y in ((-w / 2, -d), (w / 2, -d), (w / 2, 0.0), (-w / 2, 0.0))])
        tris = [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7), (0, 2, 1), (0, 3, 2)]
        out.append(props._hang(stage.shape(name, box, np.array(tris), material=white), helm["helmet"]))
    return out


def _fog(stage, helmet):
    """A film of fog on the inside of the visor, under his mouth, as S11 has it: a patch of the
    bubble's own curve, white where it has grown and clear elsewhere, ragged at its edge. Its
    material's "Reach" says how far it has spread, and "Thick" how dense it is."""
    import bpy
    from kit.stage import colour
    rings, round_ = 12, 28
    a = np.linspace(math.radians(-55.0), math.radians(55.0), round_)
    e = np.linspace(math.radians(-44.0), math.radians(-4.0), rings)
    ways = np.array([(math.sin(x) * math.cos(y), -math.cos(x) * math.cos(y), math.sin(y)) for y in e for x in a])
    triangles = []
    for i in range(rings - 1):
        for j in range(round_ - 1):
            k = i * round_ + j
            triangles += [(k, k + 1, k + round_ + 1), (k, k + round_ + 1, k + round_)]
    m = bpy.data.materials.new("helmet_fog")
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    where = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    off = nodes.new("ShaderNodeVectorMath")
    off.operation = "SUBTRACT"
    link(where, off.inputs[0])
    off.inputs[1].default_value = tuple(FOG_R * props._unit(FOG))
    squashed = nodes.new("ShaderNodeVectorMath")
    squashed.operation = "MULTIPLY"
    link(off.outputs["Vector"], squashed.inputs[0])
    squashed.inputs[1].default_value = (1.0, 1.0, 1.9)
    far = nodes.new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    link(squashed.outputs["Vector"], far.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 22.0, 4.0
    link(where, grain.inputs["Vector"])
    ragged = nodes.new("ShaderNodeMath")
    ragged.operation = "MULTIPLY_ADD"
    link(grain.outputs["Fac"], ragged.inputs[0])
    ragged.inputs[1].default_value = 0.07
    link(far.outputs["Value"], ragged.inputs[2])
    reach = nodes.new("ShaderNodeMapRange")
    reach.name = "Reach"
    link(ragged.outputs["Value"], reach.inputs["Value"])
    reach.inputs["To Min"].default_value, reach.inputs["To Max"].default_value = 1.0, 0.0
    thick = nodes.new("ShaderNodeMath")
    thick.name = "Thick"
    thick.operation = "MULTIPLY"
    link(reach.outputs["Result"], thick.inputs[0])
    lit, through = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeBsdfTranslucent")
    lit.inputs["Color"].default_value = colour("#e8f0f4")
    through.inputs["Color"].default_value = colour("#dfeaf2")
    white = nodes.new("ShaderNodeMixShader")
    white.inputs["Fac"].default_value = 0.5
    link(lit.outputs["BSDF"], white.inputs[1])
    link(through.outputs["BSDF"], white.inputs[2])
    # It glows a little, pale, as the readout under it lights it: lit only by the room's red, it
    # is a pink mask over his mouth.
    shine = nodes.new("ShaderNodeEmission")
    shine.inputs["Color"].default_value = colour("#e6f8ff")
    shine.inputs["Strength"].default_value = FOG_GLOWS
    pale = nodes.new("ShaderNodeAddShader")
    link(white.outputs["Shader"], pale.inputs[0])
    link(shine.outputs["Emission"], pale.inputs[1])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mixed = nodes.new("ShaderNodeMixShader")
    link(thick.outputs["Value"], mixed.inputs["Fac"])
    link(clear.outputs["BSDF"], mixed.inputs[1])
    link(pale.outputs["Shader"], mixed.inputs[2])
    path = nodes.new("ShaderNodeLightPath")
    skip = nodes.new("ShaderNodeMath")
    skip.operation = "MAXIMUM"
    link(path.outputs["Is Shadow Ray"], skip.inputs[0])
    link(path.outputs["Is Diffuse Ray"], skip.inputs[1])
    final = nodes.new("ShaderNodeMixShader")
    link(skip.outputs["Value"], final.inputs["Fac"])
    link(mixed.outputs["Shader"], final.inputs[1])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], final.inputs[2])
    link(final.outputs["Shader"], out.inputs["Surface"])
    patch = stage.shape("helmet_fog", ways * FOG_R, np.array(triangles), normals=-ways, material=m)
    for how in ("visible_shadow", "visible_diffuse"):
        setattr(patch, how, False)
    return props._hang(patch, helmet["helmet"]), m


FOG = (0.0, -0.91, -0.42)                    # the middle of the fog, from the middle of the bubble: under his mouth
FOG_R = 0.426                                # just inside the glass
FOG_GLOWS = 0.5                              # how strongly it glows, lit from under it by the readout
FOG_EDGE = 0.05                              # how soft its edge is (metres across the glass)


def _breath(t):
    """How far the fog has spread and how dense it is: the one enormous breath out (from f66),
    that blooms and clears; and a small one as his breathing comes back after the silence."""
    out, gone = fx.smooth(t, 2.75, 0.2), fx.smooth(t, 2.95, 0.4)
    small, small_gone = fx.smooth(t, CUES["breath"] + 0.02, 0.15), fx.smooth(t, CUES["breath"] + 0.2, 0.4)
    reach = max(0.04 + 0.24 * out * (1.0 - 0.75 * gone), 0.04 + 0.12 * small * (1.0 - 0.7 * small_gone))
    return reach, max(0.6 * out * (1.0 - gone), 0.4 * small * (1.0 - small_gone))      # a haze: his face shows through it


READOUT_BARS = (26.0, 50.0, 5)               # the readout's bars in this shot: from how far round either side of the middle, to how far, and how many a side


def _readout_arc():
    """The readout's arc of bars, as props.visor draws it but further out to either side, under
    his cheeks, with the middle left to its words. From this low camera the visor's lower rim is
    seen across his mouth, and bars there look like bared teeth."""
    r, z = props.READOUT["radius"], props.READOUT["z"]
    first, last, n = READOUT_BARS
    corners, tris = [], []
    for side in (-1, 1):
        for i in range(n):
            a = math.radians(side * (first + (last - first) * i / (n - 1)))
            u = np.array([math.cos(a), math.sin(a), 0.0])              # along the arc
            at = np.array([r * math.sin(a), -r * math.cos(a), z + 0.012 * (i / (n - 1)) ** 2])
            w, h = 0.0085, 0.016 - 0.005 * i / (n - 1)
            k = len(corners)
            corners += [at - u * w / 2 + [0, 0, -h / 2], at + u * w / 2 + [0, 0, -h / 2], at + u * w / 2 + [0, 0, h / 2], at - u * w / 2 + [0, 0, h / 2]]
            tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return np.array(corners), np.array(tris)


STENCIL = "#77746e"                          # the helmet stencilled on the locker's side, in this shot: a dull grey, a third as bright as its white
LETTERS = "#5f5c58"                          # and the hatch's AIRLOCK 00: a worn grey on its steel
MURK = (1.5, 1.6)                            # how much more of the room's red there is here than the loft has: on the deck, and thrown back up at the crown (it was the film's darkest shot)
EXPOSE = 0.6                                 # and how much brighter the whole picture is made (stops): the red murk lifted, but still the alarm's red


def _toned_down(stage):
    """So that the brightest things here are his helmet and his face: the helmet stencilled on
    the locker's side, towards us, a dull grey; the EVA under it sunk into the steel, so that
    no one reads it as a name (his is on the helmet); and the hatch's letters a worn grey."""
    from mathutils import Vector
    locker = stage.thing("loft_locker")
    names = [s.material.name if s.material else "" for s in locker.material_slots]
    locker.data.materials.append(stage.paint("helmet_locker_stencil", STENCIL, rough=0.85))
    grey = len(locker.data.materials) - 1
    to_world = locker.matrix_world
    into = to_world.inverted().to_3x3() @ Vector((0.035, 0.0, 0.0))    # into its steel side, in the locker's own terms
    sunk = set()
    for p in locker.data.polygons:
        if (to_world @ p.center).x < 0.08:                             # on its side towards us: the stencils stand off it
            if names[p.material_index] == "loft_white":
                p.material_index = grey
            elif names[p.material_index] == "loft_yellow":
                sunk.update(p.vertices)
    for i in sunk:
        locker.data.vertices[i].co += into
    stage.paint("hatch_paint_yellow", LETTERS, rough=0.75)


def _clear_of_us(stage, near=(1.6, 2.2)):
    """The rushing mist as loft.burst draws it, less the puffs that pass close in front of our
    lens, back here: big soft blots over the locker. Those nearer than near[0] are gone, and
    they thin out up to near[1]."""
    mist = stage.thing("LoftMist")
    k = mist.data.attributes.get("mist_k")
    n = len(mist.data.vertices) // 4
    if k is None or n == 0:
        return
    corners = np.empty(4 * n * 3)
    mist.data.vertices.foreach_get("co", corners)
    to_world = np.array(mist.matrix_world)
    middles = corners.reshape(n, 4, 3).mean(axis=1) @ to_world[:3, :3].T + to_world[:3, 3]
    far = np.linalg.norm(middles - np.array(stage.eye.matrix_world.translation), axis=1)
    thick = np.empty(4 * n)
    k.data.foreach_get("value", thick)
    thick *= np.repeat(np.clip((far - near[0]) / (near[1] - near[0]), 0.0, 1.0), 4)
    k.data.foreach_set("value", thick)


def _murk(stage, t):
    """The room's red, as loft.alarm has it, but more of it, throbbing with it."""
    kept = stage.kept["set"]
    throb = 0.5 + 0.5 * math.cos(4.0 * math.pi * (ALARM + t))
    stage.lit(kept["fill"], MURK[0] * (loft.RED_FILL[0] + loft.RED_FILL[1] * throb))
    stage.lit(kept["red_glow"], MURK[1] * (20.0 + 20.0 * throb))


MOTES = 360                                  # dust streaming past, towards the broken corner; then up and out at the iris


def _motes(t):
    """The dust in the air round him, streaming past towards the broken corner: each mote
    crosses a box about the deck and comes round again, wobbling. Once the iris opens the last
    air takes it all up and in to the iris and out, each mote a little after the last, faster
    and faster; and when the air has gone there is none."""
    rng = np.random.default_rng(91)
    low, high = np.array([-1.6, -0.9, DZ + 0.05]), np.array([1.0, 1.6, DZ + 1.9])
    start = rng.uniform(low, high, (MOTES, 3))
    speed = rng.uniform(0.9, 1.8, MOTES)
    way = props._unit([0.55, 0.75, 0.25])
    span = high - low
    drift = min(t, OPENS)                                              # they stop going round once the air goes up
    at = start + way * (speed * drift)[:, None]
    at = low + np.mod(at - low, span)
    at += 0.03 * np.sin(rng.uniform(0, 2 * math.pi, (MOTES, 3)) + 7.0 * t)
    size = rng.uniform(0.002, 0.005, MOTES)
    wait, takes = rng.uniform(0.0, 0.45, MOTES), rng.uniform(0.3, 0.6, MOTES)
    out = np.array([0.0, 0.0, loft.SPACE])
    if t > OPENS:
        u = np.clip((t - OPENS - wait) / takes, 0.0, 1.0) ** 2
        at = at + (out - at) * u[:, None]
        size = np.where(u < 1.0, size * (1.0 + 1.5 * u), 0.0)        # drawn out as they go; gone once out
    return at, size


# The stars through the open iris. From this far, slanting lens the loft's were three faint
# specks, and the open iris read as a black hole: here they are bigger (STAR_WIDE, of the loft's
# star cells), fewer of them are bright (STAR_FEW, the power that thins them out: the faint ones
# go) and those are STAR_BRIGHT times as bright, so that a few hard points show. Space lights
# nothing here: bright enough to be seen, it lit the iris's throat grey.
STAR_WIDE, STAR_FEW, STAR_BRIGHT = 0.12, 40.0, 6.0


def _stars():
    """For dress(): the loft's space, seen through the iris, with the stars this shot wants."""
    import bpy
    bpy.data.objects["loft_space"].visible_diffuse = False
    for node in bpy.data.materials["LoftSpace"].node_tree.nodes:
        if node.bl_idname != "ShaderNodeMath":
            continue
        if node.operation == "LESS_THAN":
            node.inputs[1].default_value = STAR_WIDE
        elif node.operation == "POWER":
            node.inputs[1].default_value = STAR_FEW
        elif node.operation == "MULTIPLY" and not node.inputs[1].is_linked:
            node.inputs[1].default_value *= STAR_BRIGHT


def dress(stage):
    import bpy
    from mathutils import Vector
    kept = stage.kept["set"]
    _stars()
    helm = kept["helmet"]
    # The readout's words a little lower on the visor's rim than props.helmet has them, under
    # his chin, for the same reason as its bars are further out (see _readout_arc).
    helm["words"].location = (0.0, -props.READOUT["radius"] + 0.004, props.READOUT["z"] - 0.016)
    helm["chin"].location = CHIN_AT
    # The blades higher up the throat (see the cheats): they hang from the hatch, which is
    # turned over, so the way up is found through it.
    for blade, _ in kept["blades"]:
        to_world = (blade.parent.matrix_world @ blade.matrix_parent_inverse).to_3x3()
        blade.location = blade.location + to_world.inverted() @ Vector((0.0, 0.0, RAISE))
    lamp, light = _bracket(stage)
    _toned_down(stage)
    stage.expose(EXPOSE)
    flash = _post(stage)
    gauge = _gauge(stage)
    _tab(stage, helm)
    levers = _levers(stage, helm)
    stencil = stage.paint("helmet_stencil", "#ece6d2", rough=0.8)
    words = props._hang(stage.words("helmet_name", "PAO", size=0.06, material=stencil, font="mono"), helm["helmet"])
    words.location, words.rotation_euler = (0.0, -0.418, -0.272), (math.radians(90.0), 0.0, 0.0)
    fog = _fog(stage, helm)
    stage.motes("helmet_motes", *_motes(0.0), material=kept["dust"])
    frost = bpy.data.materials["iris_blade"].node_tree.nodes["Principled BSDF"]
    frost.inputs["Sheen Tint"].default_value = (0.85, 0.93, 1.0, 1.0)
    frost.inputs["Sheen Roughness"].default_value = 0.35
    stage.kept["shot"] = dict(helm=helm, seed=kept["capsule"], lamp=lamp, light=light, gauge=gauge, levers=levers, fog=fog, frost=frost, flash=flash)


# ---------------------------------------------------------------- each frame

def _helmet(stage, t):
    """The helmet: in its bracket, tipped by his tugs; falling; and then on him, as props.wear
    puts it, but crooked as it jams, and coming straight as he works it down."""
    s = stage.kept["shot"]
    helm = s["helm"]
    on = _on(t)
    hung = _hung_matrix(_pulls(min(t, LETGO)))
    pack_hung = hung
    if on is None:
        put, pack = hung, pack_hung
        stage.hide(helm["helmet"], False)
        stage.hide(helm["pack"], False)
    else:
        props.wear(stage, helm, on=on, t=t)
        # Crooked as it lands, to the side he pulled it down on, and straightened as he works it.
        crooked = 11.0 * (1.0 - fx.smooth(on, 0.5, 0.2))
        bounce = 0.012 * mf.settle(t, JAM, 6.0, 12.0)
        put = props._np(helm["helmet"].matrix_world) @ props._moved(0.0, 0.0, bounce) @ props._turn(0.0, -crooked, 0.0)
        pack = props._np(helm["pack"].matrix_world)
        if t < JAM:                                                     # falling: from the bracket to his ears
            fall = ((t - LETGO) / (JAM - LETGO)) ** 2
            put = props._np(props._matrix(hung).lerp(props._matrix(put), fall))
            pack = props._np(props._matrix(pack_hung).lerp(props._matrix(pack), fall))
    helm["helmet"].matrix_world = props._matrix(put)
    helm["pack"].matrix_world = props._matrix(pack)
    a = (pack @ np.r_[props.OUTLET, 1.0])[:3]
    b = (put @ np.r_[props.PORT, 1.0])[:3]
    stage.hide(helm["hose"], False)
    stage.shape("helmet_hose", *props._tube(props._bezier(a, a + pack[:3, 2] * 0.12, b + put[:3, 1] * 0.14, b, 20), 0.022))
    stage.glows(helm["blink"], 0.0 if on is None or on < 1.0 else 8.0 * fx.pulse(t, every=1.6, on=0.18, soft=0.04))

    # The tab: taken in his paw as he tugs, hanging from the rim when not; it winds back into the
    # collar as the second latch shuts.
    rim = (put @ np.r_[TAB_AT, 1.0])[:3]
    long_ = TAB_LONG * (1.0 - fx.smooth(t, CUES["latch2"] - 0.04, 0.12))
    if 0.64 <= t < LETGO:
        end = np.asarray(stage.socket("palm_r").translation, float)      # in his paw: the strap stretches
    else:
        swing = 0.04 * mf.settle(t, LETGO, 2.2, 3.0)
        end = rim + np.array([swing, 0.5 * swing, -long_])
    if long_ < 0.01:
        stage.hide(stage.thing("helmet_tab"), True)
        stage.hide(stage.thing("helmet_tab_ring"), True)
    else:
        stage.hide(stage.thing("helmet_tab"), False)
        stage.hide(stage.thing("helmet_tab_ring"), False)
        stage.shape("helmet_tab", *props._tube([rim, 0.5 * (rim + end) + [0.0, 0.0, -0.01], end], 0.009, 6))
        way = props._unit(end - rim)
        side = props._unit(np.cross(way, [0.0, 0.0, 1.0]) + 1e-6)
        a = np.linspace(0.0, 2 * math.pi, 13)
        ring = end[None, :] + 0.028 * (np.cos(a)[:, None] * side[None, :] + (np.sin(a)[:, None] - 1.0) * way[None, :])
        stage.shape("helmet_tab_ring", *props._tube(ring, 0.007, 6))

    # The two front latches' levers: open, sticking out from the collar, until each snaps shut.
    for lever, (x, when) in zip(s["levers"], ((-0.296, CUES["latch1"]), (0.296, CUES["latch2"]))):
        shut = fx.smooth(t, when - 1.5 / 24.0, 1.5 / 24.0) + 0.12 * mf.settle(t, when, 7.0, 14.0)
        out = math.atan2(x, 0.296)                                      # which way the latch faces, out from the collar
        turn = np.eye(4)
        turn[:3, :3] = props._about([1.0, 0.0, 0.0], 70.0 * (1.0 - shut))   # about its hinge, along the collar
        place = props._moved(x * 1.03, -0.296 * 1.03, -0.30) @ props._turn(0.0, 0.0, math.degrees(out)) @ turn
        lever.matrix_parent_inverse.identity()
        lever.matrix_basis = props._matrix(place)
        stage.hide(lever, on is None or t > when + 0.2)


def tick(stage, t):
    s = stage.kept["shot"]
    loft.alarm(stage, ALARM + t)
    _murk(stage, t)
    loft.crack(stage, 1.0)
    loft.burst(stage, BURST + t)
    _clear_of_us(stage)
    opened = fx.smooth(t, OPENS, OPEN_FOR)
    loft.iris(stage, opened)
    loft.vent(stage, t - OPENS - 0.05 if t >= OPENS else -1.0)
    loft.locker(stage, 0.0)
    loft.helmet(stage, False)
    loft.capsule(stage, False)
    # The lantern, low, swinging still from the lurch; it gutters as the air goes, and is out.
    out = 0.22 * (1.0 - fx.smooth(t, SLAP_AT + 0.25, 0.5)) * (0.75 + 0.25 * fx.flicker(t, 3, 7.0))
    loft.lantern(stage, out, swing=9.0 * math.sin(2 * math.pi * t / 2.3 + 0.6) * math.exp(-0.25 * t))
    # Once the air has gone, nothing moves: no mist, no dust.
    for name in ("LoftMist", "LoftJet", "LoftGust", "LoftPapers", "LoftVent"):
        thing = stage.thing(name)
        if t >= SILENCE:
            stage.hide(thing, True)
        elif name != "LoftVent":
            stage.hide(thing, t > OPENS + 0.5)
        else:
            stage.hide(thing, False)
    at, size = _motes(t)
    at, size = loft._clear_of_lens(stage, at[size > 0.0], size[size > 0.0])
    if t < SILENCE and len(at):
        stage.motes("helmet_motes", at, size, material=stage.kept["set"]["dust"])
        stage.hide(stage.thing("helmet_motes"), False)
    else:
        stage.hide(stage.thing("helmet_motes"), True)

    _helmet(stage, t)
    # The seed, clamped to his chest under his far arm, its green hidden in his arms.
    seed = s["seed"]
    body = props._np(stage.socket("body"))
    seed["capsule"].matrix_world = props._matrix(body @ props._moved(0.0, -0.341, 0.5 - 0.3874) @ props._moved(0.0, 0.0, -props.GRIP))
    stage.hide(seed["capsule"], False)
    props.frost(stage, seed, k=0.0)
    props.readout(stage, seed, k=1.0)
    props.glow(stage, seed, 0.35)

    # The bracket's lamp blinks on the beat, calling him, until the helmet is on.
    beat = (t * 24.0) % 15.0
    blink = math.exp(-beat / 2.5) if t < POP else 0.0
    stage.glows(s["lamp"], 0.3 + 9.0 * blink if t < POP + 0.3 else 0.0)
    stage.lit(s["light"], 6.0 * blink)

    # The readout flickers on, and stays.
    wake = t - CUES["readout"] + 0.5 / 24.0                             # on from the cue's own frame (f58)
    k = 0.0 if wake < 0 else (1.0, 0.15, 1.0, 0.5, 1.0)[min(4, int(wake * 24.0))]
    props.visor(stage, s["helm"], k=k, text="O2 100")
    stage.shape("helmet_readout_arc", *_readout_arc())
    stage.glows(s["helm"]["glow"], READOUT_GLOWS * k)
    stage.lit(s["helm"]["chin"], CHIN * k)                              # in the dark, it is the light on his face
    stage.lit(stage.thing("HelmetFill"), FILL[0] + (FILL[1] - FILL[0]) * fx.smooth(t, CUES["readout"], 0.2))
    reach, thick = _breath(t)
    fog, m = s["fog"]
    stage.hide(fog, thick <= 0.005 or _on(t) is None)
    nodes = m.node_tree.nodes
    nodes["Reach"].inputs["From Min"].default_value, nodes["Reach"].inputs["From Max"].default_value = reach - FOG_EDGE, reach + FOG_EDGE
    nodes["Thick"].inputs[1].default_value = thick

    # The gauge: the dome's air running out, and gone.
    count = "06" if t < 0.75 else "05" if t < CUES["readout"] - 0.5 / 24.0 else "04" if t < 4.21 else "03" if t < 4.38 else "02" if t < 4.58 else "01" if t < 4.83 else "00"
    stage.words("helmet_gauge_count", count, size=0.15 * GAUGE_SIZE)
    dark = t >= 5.12
    stage.hide(stage.thing("helmet_gauge_count"), dark)
    stage.hide(stage.thing("helmet_gauge_name"), dark)
    stage.glows(s["gauge"], 2.5 * (1.0 if count != "00" else 0.6 + 0.4 * fx.pulse(t, every=0.25, on=0.5, soft=0.02)))

    # The button goes down as his paw lands on it, stays down under it, and comes up as he lets
    # go. It glows, waiting, until it is slapped; then it flares white-hot, and goes out: the
    # airlock has heard him.
    press = 0.015 * fx.smooth(t, SLAP_AT - 1.0 / 24.0, 1.0 / 24.0) * (1.0 - fx.smooth(t, SLAP_AT + 0.2, 0.15))
    for name in ("helmet_button", "helmet_button_lit"):
        stage.thing(name).location = (0.0, 0.0, -press)
    waits = BUTTON_GLOWS[0] * (1.0 + 1.5 * math.exp(-((t * 24.0) % 15.0) / 3.0))        # throbbing on the beat, to draw the eye to it
    lit = waits if t < SLAP_AT - 0.5 / 24.0 else BUTTON_GLOWS[1] * math.exp(-max(0.0, t - SLAP_AT - FLARE[0]) / FLARE[1])
    flash, lamp, burst = s["flash"]
    stage.glows(flash, lit)
    stage.hide(stage.thing("helmet_button_lit"), lit < 0.05)
    stage.lit(lamp, lit)
    stage.lit(burst, FLARE[2] * lit / BUTTON_GLOWS[1] if t >= SLAP_AT - 0.5 / 24.0 else 0.0)
    # Frost creeps over the blades in the cold, once the air has gone.
    s["frost"].inputs["Sheen Weight"].default_value = 0.9 * fx.smooth(t, SILENCE - 0.1, 1.5)
