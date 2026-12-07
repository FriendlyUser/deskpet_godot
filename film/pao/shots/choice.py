"""He closes his mouth on the seed and hugs it instead; the pane bursts, and he curls round it and runs.

S07. Close-up on the loft's "hug" axis, the set-up of S05 continued (capsule.hug): the camera
goes on pushing in until frame 90, then is still. Pao behind the capsule's table, gold on him
from above and green from below, and over his right shoulder (our left), through the broken
corner, the cracked pane, small and soft.

His mouth is still wide over the seed and his eyes on it. His tummy rumbles; his eyes flick down
to it and back. His mouth closes, slowly; he swallows nothing; his ears droop. He steps back from
the table, lowers the seed and looks at it, and his ears come up; he folds his arms over it and
hugs it to his chest, his eyes shut in a smile, his cheek on the glass (a tap), and his tail
wags once. The hug holds. The lantern begins to sway as the dome groans: his eyes open halfway
and slide down to his belly. Then up, and round over his shoulder to the window: the focus goes
to the pane as its cracks creep out and the thread of mist thickens. It bursts, and the picture
jolts; he flinches back from it, to us: eyes wide, pupils tiny, ears back. The alarm; he curls
over the seed, away from the window, while the room's air and papers stream past him to the
corner, and the drawing of the keepers with a panda cub, torn from the wall behind us, tumbles
past the lens. A cyan light blinks on off to our left (the lamp on the helmet's bracket, on the
beat, as in S08 and S09) and washes his face through the red; his head comes up to it, and he
scrambles out of the picture that way, the seed clamped to his chest: the cut is on the move,
as he goes. From here on his paws stay at his chest.

Cheats, as a cinema cheats. He steps half a step back from the table to lower the seed, as he
could not hold it lower than its top over the table. The cyan light is the shot's own lamp, off
to our left. The keepers' drawing is the shot's own flat: the one on the wall is hidden (S05).
"""
import math

import numpy as np

from kit import acting, fx
from kit.panda import mf

from .. import moves, pictures, props, world
from ..sets import loft
from . import capsule as s05

FRAMES = 195
SET = "loft"
CUES = {"rumble": 0.625, "closes": 1.250, "hug": 3.000, "tap": 3.333, "sway": 5.000, "creak": 5.833, "crack": 6.250, "alarm": 6.500,
        "portrait": 6.917, "blink": 7.500, "exits": 7.750}
STILLS = (0.3, 0.9, 1.9, 2.75, 3.45, 5.3, 6.1, 6.3, 7.08, 7.6, 7.95)

SINCE = 6.25                        # how long the set-up has run as this shot begins: S05 and the insert S06
HEADING = s05.HEADING
BACK = 0.16                         # how far he steps back from the table as he lowers the seed (its foot then clears the table's edge)
BRACE = 0.06                        # and how much further back the rushing air pulls him as he curls
TEARS = (6.85, 7.2, 7.55)           # when the three drawings tear free (the sound's paper, at alarm + 0.35, 0.7 and 1.05)
HEARTS = (0.625, 1.875, 3.125, 4.375)   # his heart's slow beats in the sound (every 30 frames from S06's "heart", until the pane goes)

# His arms (raised, forward, across, bent, rolled), each found with the model's own reach for
# his paws either side of the glass; none bends past 26.
UP = s05.UP                                                                                     # up under his chin, as S05 ends
LOOK = dict(arm_l=(9.75, 56.0, 59.5, 22.0, 0.0), arm_r=(9.75, 56.0, 59.5, 22.0, 0.0))         # lowered and held out, to look at it: paws 0.4 out and 0.48 up, bowed 6
HUG = dict(arm_l=(20.94, 53.0, 75.0, 13.3, 0.0), arm_r=(20.94, 53.0, 75.0, 13.3, 0.0))        # folded over it, hugged to his chest: paws 0.34 out and 0.52 up, bowed 2
# His head laid on it: the right of his jaw on its cap, his head tilted over to it, and nodded
# and turned to it a little, so that his face is still to us (the camera is under it: nodded
# further, the top of his head was all we saw). Nodded, tilted, turned; and his body bowed so.
LAID = (10.0, -26.0, -4.0)
BOWED = 8.0
CHEST = props.ARMS["chest"]                                                                     # clamped to his chest, as he runs (and in S09 and S11)

# The way he runs: off to our left and a little away, behind the chair; and how fast.
_WAY = np.array([-1.0, 0.15]) / math.hypot(1.0, 0.15)
WAY = np.array([_WAY[0] * math.cos(math.radians(HEADING)) - _WAY[1] * math.sin(math.radians(HEADING)),
                _WAY[0] * math.sin(math.radians(HEADING)) + _WAY[1] * math.cos(math.radians(HEADING)), 0.0])
AWAY = math.degrees(math.atan2(WAY[0], -WAY[1]))
RUN = 3.0                           # a scramble: half out of the picture by the cut, which is on the move

# The cyan light that calls him, off to our left (in his own terms), and the keepers' drawing.
CALL = (-1.5, -0.7, 1.25)
KEEPERS = [d for d in loft.DRAWINGS if d[0] == "keepers"][0]


# ---------------------------------------------------------------- where he is

def place(t):
    """Where he stands, which way he faces, and how far he has run: on his mark; half a step
    back from the table as he lowers the seed; and from "exits", scrambling off to our left."""
    curl = fx.smooth(t, CUES["alarm"], 0.35) * (1.0 - fx.smooth(t, CUES["blink"], 0.3))
    stood = s05.own(0.0, s05.STEP + (BACK - s05.STEP) * fx.smooth(t, 2.38, 0.42) + BRACE * curl, 0.0)
    run = max(0.0, t - CUES["exits"])
    ease = 0.15
    far = RUN * (run - ease / 2 if run >= ease else run * run / (2 * ease))
    heading = moves.turned(HEADING, AWAY, fx.smooth(t, CUES["exits"] - 0.05, 0.22))
    return stood + WAY * far, heading, far


def eyes(t):
    """Roughly where his eyes are, for the focus: over his feet, lower and further forward as he
    curls over the seed."""
    at, heading, _ = place(t)
    ahead = np.array([math.sin(math.radians(heading)), -math.cos(math.radians(heading)), 0.0])
    curl = fx.smooth(t, CUES["alarm"], 0.35) * (1.0 - fx.smooth(t, CUES["blink"], 0.3))
    return at + ahead * (0.27 + 0.2 * curl) + np.array([0.0, 0.0, 0.80 - 0.2 * curl])


# ---------------------------------------------------------------- the camera

def camera(t):
    cam = s05.hug(t + SINCE)
    at = np.array(cam["at"])
    near = math.dist(at, eyes(t))
    far = math.dist(at, loft.PANE)
    # The focus goes out to the pane as he turns to it (f138-148), and snaps back to him as it
    # bursts (f150-152): eased in dioptres, as a focus puller's hand moves.
    out = fx.smooth(t, 5.75, 0.417) * (1.0 - fx.smooth(t, CUES["crack"], 0.083))
    cam["focus"] = 1.0 / ((1.0 - out) / near + out / far)
    # The jolt: two frames, as the pane goes.
    if CUES["crack"] <= t < CUES["crack"] + 2.0 / 24.0:
        hit = 1.0 if t < CUES["crack"] + 1.0 / 24.0 else 0.45
        cam["at"] = tuple(at + np.array([0.012, -0.01, -0.025]) * hit)
        cam["look"] = tuple(np.array(cam["look"]) + np.array([-0.02, 0.015, 0.03]) * hit)
        cam["roll"] = 1.6 * hit
    return cam


# ---------------------------------------------------------------- his acting

def rumble(t, start, length=1.2):
    """His tummy rumbling: the belly quivers, as the model's own idle rumble has it."""
    u = t - start
    if u < 0.0 or u > length:
        return {}
    k = mf.hold(t, start, start + length, 0.15) * math.exp(-1.2 * u)
    wobble = -math.sin(2 * math.pi * 3.0 * u) * k
    return dict(plump=0.07 * wobble, x=0.8 * wobble)


def act(t):
    c = CUES
    at, heading, far = place(t)
    pose = dict(at=tuple(at), heading=heading)

    # How he holds the seed: up under his chin; lowered, to look at it; folded in his arms
    # against his chest; and, as he runs, clamped there.
    lower = fx.smooth(t, 2.55, 0.4)
    hug = fx.smooth(t, c["hug"] - 0.02, 0.35)
    clamp = fx.smooth(t, c["exits"] - 0.1, 0.2)
    for side in ("arm_l", "arm_r"):
        a = mf.mix(mf.mix(mf.mix(UP[side], LOOK[side], lower), HUG[side], hug), CHEST[side], clamp)
        pose[side] = a
    pose["bow"] = -2.0 + 6.0 * lower - 4.0 * hug

    # Mouth wide over it, his head a little tipped back and his eyes locked on it, as S05 left
    # him; then his mouth closes, slowly, and he swallows nothing. From this low camera his eyes
    # alone, turned down to it, seem to look at us: his head does much of the look (s05.gaze),
    # as far as it can without his chin on its ring, and his eyes the rest.
    closes = fx.smooth(t, c["closes"], 1.0)
    pose["mouth"] = s05.GAPE * (1.0 - closes)
    gulp = mf.kick(t, 2.3, 9.0)
    pose["head_squash"] = 0.04 * gulp
    seed = s05.SEED_HELD + (np.array(s05.own(0.0, BACK - 0.40, 0.48 - props.GRIP + props.SEED)) - s05.SEED_HELD) * lower
    seen = s05.gaze(dict(pose, head_nod=0.0), seed, head=0.6, most=2.0, strong=1.8)
    pose["head_yaw"] = seen["head_yaw"]
    pose["head_nod"] = seen["head_nod"] + 2.0 * gulp - s05.TIPPED * (1.0 - lower)     # tipped back a little, as S05 left him, until he lowers it
    lx, ly = seen["look"]
    pose["head_nod"] -= 9.0 * mf.bump(t, 2.9, 0.45)         # his chin up a little as he gathers it in to him

    # The rumble: his eyes flick down to his belly, and back.
    _add(pose, rumble(t, c["rumble"]))
    flick = mf.hold(t, c["rumble"] + 0.12, c["rumble"] + 0.42, 0.06)
    ly = ly * (1.0 - flick) - 3.0 * flick
    pose["head_nod"] += 3.0 * flick                          # his eyes are already as far down as they go: his head dips with them (more, and his lip meets the ring)

    # His ears droop as his mouth closes, and come up as he looks at it in his paws.
    droop = fx.smooth(t, c["closes"] + 0.2, 0.8) * (1.0 - fx.smooth(t, 2.55, 0.4))
    ears = 14.0 * droop

    # The hug: his eyes shut in a smile, his head down on the glass, cheek to it (the tap), his
    # tail wags once; then a slow breath, and a tiny rock.
    on = fx.smooth(t, c["hug"] + 0.05, c["tap"] - c["hug"])
    lay = on * (1.0 - fx.smooth(t, 5.6, 0.35))
    pose["head_nod"] = pose["head_nod"] * (1.0 - lay) + LAID[0] * lay
    pose["head_tilt"] = LAID[1] * lay
    pose["head_yaw"] = pose["head_yaw"] * (1.0 - lay) + LAID[2] * lay
    pose["bow"] += BOWED * lay
    tap = mf.kick(t, c["tap"], 12.0)
    pose["head_squash"] += 0.03 * tap
    wag = mf.bump(t, c["tap"] + 0.05, 0.45)
    pose["tail"] = (24.0 * wag * math.sin(2 * math.pi * (t - c["tap"] - 0.05) / 0.45), 10.0 * wag)
    held = mf.hold(t, c["tap"], c["crack"], 0.4)
    slow = math.sin(2 * math.pi * (t - c["tap"]) / 2.6)
    pose["breath"] = 0.5 + 0.5 * slow * held
    pose["rock"] = 1.4 * math.sin(2 * math.pi * (t - c["tap"]) / 3.1) * held
    # and his cheek nestles into it a little with each breath.
    pose["head_tilt"] -= 2.0 * slow * held * lay

    # The dome groans: his lids open halfway and his eyes slide down to his belly. Then up, and
    # round over his right shoulder to the window, his head turning with them.
    gone = fx.smooth(t, c["sway"] + 0.15, 0.35)              # the bliss of the hug is over, for good
    sly = gone * (1.0 - fx.smooth(t, 5.62, 0.2))
    ly = ly * (1.0 - sly) - 2.0 * sly
    turn = fx.smooth(t, 5.62, 0.55) * (1.0 - fx.smooth(t, c["crack"] + 0.02, 0.14))    # and as it bursts, he flinches back from it, to us
    window = moves.look_at(dict(at=pose["at"], heading=heading, head_yaw=0.0, head_nod=0.0), tuple(loft.PANE), head=0.65)
    pose["head_yaw"] = pose["head_yaw"] * (1.0 - turn) + window["head_yaw"] * turn
    pose["head_nod"] = pose["head_nod"] * (1.0 - turn) + window["head_nod"] * turn
    pose["twist"] = -14.0 * turn
    lx = lx * (1.0 - turn) + window["look"][0] * turn
    ly = ly * (1.0 - turn) + window["look"][1] * turn
    pose["head_nod"] -= 10.0 * mf.bump(t, 5.55, 0.45)        # his head comes up off the glass before it turns

    # The burst: a start, eyes wide, pupils tiny, ears back; then, from the alarm, he curls over
    # the seed, away from the window, his head tucked down on it, trembling, his eyes still wide
    # (screwed shut, they read as asleep).
    scared = fx.smooth(t, c["crack"], 0.06) * (1.0 - fx.smooth(t, c["alarm"] + 0.1, 0.3))
    start = mf.kick(t, c["crack"], 8.0)
    pose["squash"] = -0.04 * start
    pose["head_nod"] -= 10.0 * scared                       # his head jerks back, chin up
    curl = fx.smooth(t, c["alarm"], 0.35) * (1.0 - fx.smooth(t, c["blink"], 0.3))
    pose["bow"] += 22.0 * curl
    pose["crouch"] = 14.0 * curl
    pose["twist"] += 22.0 * curl
    pose["head_yaw"] += 26.0 * curl
    pose["head_nod"] += 10.0 * curl
    pose["head_tilt"] += 10.0 * curl
    tremble = curl * 0.6 * math.sin(2 * math.pi * 11.0 * t)
    pose["rock"] += tremble

    # The call: his head comes up to it, to our left, eyes wide; and he runs.
    call = fx.smooth(t, c["blink"] + 0.05, 0.25)
    pose["head_yaw"] += -34.0 * call * (1.0 - clamp)
    pose["head_nod"] -= 8.0 * call
    lx = lx * (1.0 - call) - 1.6 * call * (1.0 - clamp)
    ly = ly * (1.0 - call)
    if far > 0.0:
        legs = acting.waddle(far * moves.UNIT, lively=1.3)
        for key in ("foot_l", "foot_r"):
            pose[key] = legs[key]
        for key in ("rock", "crouch", "plump", "bow", "head_nod", "head_tilt"):
            pose[key] = pose.get(key, 0.0) + legs[key] * clamp
        pose["bow"] += 8.0 * clamp                       # leaning into the run
    pose["look"] = (lx, ly)

    # His face, beat by beat.
    pose = moves.face(pose, "hungry", 1.0 - closes)
    pose = moves.face(pose, "tender", fx.smooth(t, 2.55, 0.4) * (1.0 - on))
    pose = moves.face(pose, "happy", on * (1.0 - gone))
    pose = moves.face(pose, "scared", 0.3 * turn)            # uneasy, as the pane creaks
    pose = moves.face(pose, "scared", scared)
    pose = moves.face(pose, "scared", curl)
    pose = moves.face(pose, "awe", call * 0.7)
    # His mouth: wide, and closing slowly; a little open, wary, from his head coming up off the
    # glass to the burst (shut, the model's mouth smiles); a gasp at the burst, a little open as
    # he curls, open as he runs.
    wary = fx.smooth(t, 5.5, 0.25) * (1.0 - fx.smooth(t, c["crack"], 0.1))
    pose["mouth"] = s05.GAPE * (1.0 - closes) + 0.12 * wary + 0.4 * scared + 0.16 * curl * (1.0 - call) + 0.2 * call
    # His lids: blinks now and then, shut in a smile in the hug, half open as he eyes his belly;
    # wide open once the pane goes, and as he curls.
    calm = 1.0 - max(scared, curl)
    # Seen from below, eyes turned down look at the lens: his upper lids come down with them, as
    # lids do; and his lower lids open from the bliss S05 left them in as he stares at the seed.
    dreamy = 1.0 - fx.smooth(t, 0.1, 0.4)
    down = 0.3 * max(0.0, -ly) / 3.0 * (1.0 - turn) * (1.0 - call) * (1.0 - dreamy) + 0.25 * flick
    # In the hug they shut as a smile shuts them, from below: drawn down from above as well, the
    # lids drew two lines across each eye, and it read as a squint.
    smile = on * (1.0 - gone)
    lid = calm * (1.0 - smile) * max(moves.blinks(t + SINCE, seed=11), 0.5 * sly, down, 0.1 * dreamy)
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    low = max(smile, s05.BLISS * dreamy)
    pose["eyes"] = ((max(lu, lid) * (1.0 - smile), max(ll, low)), (max(ru, lid) * (1.0 - smile), max(rl, low)))
    back_ears = 22.0 * max(scared, curl)
    _add(pose, dict(ears=((ears + 8.0 * back_ears / 22.0, ears + back_ears), (ears + 8.0 * back_ears / 22.0, ears + back_ears))))
    return pose


def _add(pose, more):
    return s05._add(pose, more)


# ---------------------------------------------------------------- the stage

def keepers_flat(stage):
    """The keepers' drawing, as a flat of its own, to tumble past the lens: the one on the
    wall is hidden (it hangs behind the camera, for this set-up)."""
    name, _, _, wide, _ = KEEPERS
    flat = stage.picture("choice_keepers", pictures.made(name), at=(0.0, 0.0, -60.0), wide=wide, turn=(0.0, 0.0, 0.0), glows=0.35)
    flat.visible_shadow = False
    return flat


def fly_keepers(stage, t):
    """The keepers' drawing, torn loose behind the camera, tumbling past the lens face to us
    (f166-174), and off through the room to the broken corner."""
    flat = stage.kept["choice"]["keepers"]
    s = (t - TEARS[0]) / 0.6
    if s <= 0.0 or s >= 1.0:
        stage.hide(flat, True)
        return
    eye = stage.eye.matrix_world
    at = np.array(eye.translation)
    right, up, ahead = np.array(eye.col[0][:3]), np.array(eye.col[1][:3]), -np.array(eye.col[2][:3])
    # From over the lens, on our right, it swoops past close; at READ (f170) it is a metre off,
    # a little right of the middle and square on, so that all six of them are seen and nearly
    # sharp; then it goes away up to the left, towards the broken corner: up and over his head
    # first, still in front of him, and only then away into the room (straight there, it went
    # through his head). Ahead, right and up of the lens, at s = 0, 0.4, 0.7 and 1.
    way = ((0.1, 0.55, 0.45), (1.05, 0.12, 0.03), (1.1, -0.6, 0.7), (2.8, -1.4, 1.5))
    k = np.interp(s, (0.0, 0.4, 0.7, 1.0), (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0))
    a, r, u = fx.path(way, k)
    middle = at + ahead * a + right * r + up * u
    # Face to the camera, rolling and tipping as it tumbles: square on as it passes.
    roll = math.radians(-40.0 + 100.0 * s)
    tip = math.radians(30.0 * math.sin(2 * math.pi * (s - 0.4)))
    x = math.cos(roll) * right + math.sin(roll) * up
    y = -math.sin(roll) * right + math.cos(roll) * up
    z = -ahead
    y, z = math.cos(tip) * y + math.sin(tip) * z, -math.sin(tip) * y + math.cos(tip) * z
    put = np.eye(4)
    put[:3, 0], put[:3, 1], put[:3, 2], put[:3, 3] = x, y, z, middle
    flat.matrix_world = props._matrix(put)
    stage.hide(flat, False)


def fly_drawings(stage, t):
    """Two of the drawings on the wall tear loose and fly up to the broken corner, tumbling."""
    from mathutils import Matrix
    for i, tears in ((1, TEARS[1]), (2, TEARS[2])):
        thing, top = stage.kept["set"]["drawings"][i]
        s = (t - tears) / 0.7
        if s <= 0.0:
            continue
        if s >= 1.0:
            stage.hide(thing, True)
            continue
        start = top[:3, 3]
        gate = np.array([1.95, 2.55, 2.4])
        mid = start + np.array([-0.35, 0.0, 0.45])
        at = (1 - s) ** 2 * start + 2 * (1 - s) * s * mid + s * s * gate
        spin = Matrix.Rotation(7.0 * s * (1.0 if i == 1 else -1.0), 4, "Y") @ Matrix.Rotation(-1.2 - 3.0 * s, 4, "X")
        put = Matrix(top.tolist())
        put.translation = at.tolist()
        thing.matrix_world = put @ spin
        stage.hide(thing, False)


def dress(stage):
    kept = stage.kept["set"]
    s05.lower_table(stage)
    s05.cap_ring(stage)
    props.shoot(stage, kept["capsule"])
    stage.hide(kept["drawings"][0][0])
    thing = stage.shape("CapsuleThread", np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=stage.thing("LoftJet").active_material)
    thing.visible_shadow = False
    call = loft._unseen(stage.spot(at=tuple(s05.own(*CALL)), look=tuple(eyes(CUES["blink"])), strength=0.0, colour=world.CYAN, cone=55.0,
                                   edge=0.7, size=0.2, name="ChoiceCall"))
    stage.kept["choice"] = dict(keepers=keepers_flat(stage), call=call)


def tick(stage, t):
    c = CUES
    kept = stage.kept["set"]
    capsule = kept["capsule"]
    tau = t + SINCE

    # The lantern: still rocking a little from S05, then swaying as the dome groans; a lurch as
    # the pane goes, and it gutters.
    sway = fx.smooth(t, c["sway"], 0.6) * 7.0 * math.sin(2 * math.pi * (t - c["sway"]) / 1.7)
    lurch = 16.0 * mf.kick(t, c["crack"], 2.2) * math.cos(2 * math.pi * (t - c["crack"]) / 1.3) if t >= c["crack"] else 0.0
    burns = 1.0 if t < c["crack"] else 0.35 + 0.65 * math.exp(-(t - c["crack"]) / 0.8) * fx.flicker(t, seed=7, rate=7.0, depth=0.7)
    s05.lantern(stage, burns, s05.swing(tau) + sway + lurch)

    # The pane: its cracks creep out from "creak" to "crack", and it bursts; the alarm.
    spread = fx.smooth(t, c["creak"], c["crack"] - c["creak"])
    loft.crack(stage, 0.3 + 0.7 * spread)
    s05.cracks(stage, spread)                               # and they glow brighter as they spread
    loft.burst(stage, t - c["crack"])
    loft.alarm(stage, t - c["alarm"])
    loft.iris(stage, 0.0)
    loft.vent(stage, -1.0)
    loft.locker(stage, 0.0)
    loft.helmet(stage, True)
    loft.dust(stage, tau)
    loft.capsule(stage, False)
    if t < c["crack"]:
        s05.thread(stage, tau, 1.0 + 1.6 * fx.smooth(t, 5.6, 0.65))
    else:
        loft._nothing(stage, "CapsuleThread")

    # The seed, in his paws: the frost nearly gone (his breath cleared it in S06); it glows its
    # brightest through the hug, swelling with each beat of his heart as in S06, and its green is
    # hidden in his arms once he curls round it.
    props.carry(stage, capsule, "chest", t)
    props.frost(stage, capsule, k=0.18)
    props.readout(stage, capsule, k=1.0)
    beats = sum(mf.bump(t, at - 0.04, 0.2) + 0.7 * mf.bump(t, at + 0.22, 0.2) for at in HEARTS)
    props.glow(stage, capsule, k=2.0 + 0.2 * mf.hold(t, c["hug"], c["sway"], 0.5) + 0.4 * beats - 1.2 * fx.smooth(t, c["alarm"], 0.5))

    # The drawings: the keepers' past the lens, two more off the wall.
    fly_keepers(stage, t)
    fly_drawings(stage, t)

    # The call: the cyan lamp on the helmet's bracket, off to our left, blinks for the first time
    # (on the beat, every 15 frames, as S08 and S09 have it), and washes across his face.
    call = stage.kept["choice"]["call"]
    # Strong enough to be cyan on him through the red (weaker, the two lights made white), and
    # slow enough to fade that it is still on him as his head comes up to it.
    since = (t - c["blink"]) * 24.0
    on = math.exp(-since / 8.0) if since >= 0.0 else 0.0
    loft._aim_at(call, tuple(s05.own(*CALL)), tuple(eyes(t) + np.array([0.0, 0.0, -0.1]) + s05.LEFT * (0.2 - 0.4 * fx.smooth(t, c["blink"], 0.3))))
    stage.lit(call, 900.0 * on)
    s05.wet(stage, act(t))
