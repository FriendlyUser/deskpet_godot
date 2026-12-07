"""His mouth closes on the seed, and he lowers it from his mouth and hugs it instead; the pane bursts, and he curls round it and runs.

S07. Close-up on the loft's "hug" axis, the set-up of S05 continued (capsule.hug): the camera
goes on pushing in until frame 90, then is still. Pao behind the capsule's table, in a pool of
gold from above and green from below, and over his right shoulder (our left), through the broken
corner, the cracked pane, round in its ring and soft.

The seed is at his mouth, tipped away, his head bowed into it, his mouth open for a bite an inch
from the glass and his eyes on it, as S05 left him. His tummy rumbles; his eyes flick down to
it and back. His mouth closes, slowly; he swallows nothing; his ears droop. Then he lowers it
from his mouth to his chest in one clear move, as he steps back from the table (that move is
the choice), and the camera backs off and comes down with it, so that the whole capsule is in
the picture under his chin. He looks at it, and his ears come up; he folds his arms over it and
hugs it, his eyes shut in a smile, his cheek on the glass (a tap) and the seed's green on his
cheek, and his tail wags once. The hug holds. The lantern begins to sway as the dome groans: his
eyes open halfway and slide down to his belly. Then up, and round over his shoulder to the
window: the focus goes to the pane, whole in the picture, as its cracks creep out and the thread
of mist thickens. It bursts: its pieces fly, some in at us past the lens, a white jet of air
streams out of the hole, a cold flash lights him, and the picture jolts; he flinches back from
it, to us: eyes wide, pupils tiny, ears back. The alarm; he folds down over the seed, his head
tucked to it, three-quarter to us, his eyes on it and a sliver of its green between his paws:
he covers the seed, not himself. The room's air and papers stream past him to the corner, and
once his curl has landed, the drawing of the keepers with a panda cub, torn from the wall behind
us, tumbles past the lens. A cyan light blinks on off to our left (the lamp on the helmet's
bracket, on the beat, as in S08 and S09) and washes his face through the red; his eyes go to it,
his head follows them, and he scrambles out of the picture that way, the seed clamped to his
chest under his chin: the cut is on the move, as he goes. From here on his paws stay at his
chest.

Cheats, as a cinema cheats. He steps half a step back from the table to lower the seed, as he
could not hold it lower than its top over the table, and the table is lower still than S05 has
it. The pane is S05's cheated pane (capsule.cheat_pane), and some of its pieces are thrown in at
the room. The cyan light and the burst's flash are the shot's own lamps. The keepers' drawing is
the shot's own flat: the one on the wall is hidden (S05).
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
TEARS = (6.9, 7.2, 7.55)            # when the three drawings tear free (the sound's paper, at alarm + 0.35, 0.7 and 1.05): the keepers' once his curl has landed
FLIES = 0.8                         # how long the keepers' drawing takes to go by (slow enough to be seen: who they were)
HEARTS = (0.625, 1.875, 3.125, 4.375)   # his heart's slow beats in the sound (every 30 frames from S06's "heart", until the pane goes)

# His arms (raised, forward, across, bent, rolled), each found with the model's own reach for
# his paws either side of the glass; none bends past 26.
# S05 ends, and this shot begins, on the bite (s05.BITE): the glass at his mouth, beside his
# muzzle, tipped away, his head bowed into it and his mouth open an inch from it. His mouth
# closes; and he lowers it from his mouth, down and in to the middle, upright, LOWERED, in one
# clear move, as he steps back: that move is the choice. He looks at it there, then hugs it.
LOWER = 2.55                        # when he lowers it, and how long he takes
LOWERS = 0.4
LOWERED = dict(arm_l=(6.93, 38.74, 59.0, 28.0, 0.0), arm_r=(6.93, 38.74, 59.0, 28.0, 0.0))    # paws 0.36 out and 0.41 up, bowed 6
HUG = dict(arm_l=(20.94, 53.0, 75.0, 13.3, 0.0), arm_r=(20.94, 53.0, 75.0, 13.3, 0.0))        # folded over it, hugged to his chest: paws 0.34 out and 0.52 up, bowed 2
# His head laid on it: the right of his jaw on its cap, his head tilted over to it, and nodded
# and turned to it a little, so that his face is still to us (the camera is under it: nodded
# further, the top of his head was all we saw). Nodded, tilted, turned; and his body bowed so.
LAID = (10.0, -26.0, -4.0)
BOWED = 8.0
# As he curls over it after the alarm, his head goes down to it so again, his cheek to its cap and
# his face still to us, as he folds over it, crouched and bowed (nodded further, from this low
# camera, we saw the top of his head and not his face, nor the seed).
CURLED = (14.0, -18.0, -2.0)
# and his eyes are on it, under his chin, his lids following them down (screwed half shut in a
# wince, they read as sleepy, or smug).
ON_IT = (0.4, -2.4)
CHEST = props.ARMS["chest"]                                                                     # clamped to his chest, as he runs (and in S09 and S11)
# and, as he turns to run, a little higher and tighter, so that it stays under his chin as his
# bow unwinds (it sank to his belly).
CLAMPED = {side: (a[0] + 7.0, a[1], a[2] + 3.0, a[3], a[4]) for side, a in CHEST.items()}

# The way he runs: off to our left and a little away, behind the chair; and how fast.
_WAY = np.array([-1.0, 0.15]) / math.hypot(1.0, 0.15)
WAY = np.array([_WAY[0] * math.cos(math.radians(HEADING)) - _WAY[1] * math.sin(math.radians(HEADING)),
                _WAY[0] * math.sin(math.radians(HEADING)) + _WAY[1] * math.cos(math.radians(HEADING)), 0.0])
AWAY = math.degrees(math.atan2(WAY[0], -WAY[1]))
RUN = 3.0                           # a scramble: half out of the picture by the cut, which is on the move

# The cyan light that calls him, off to our left (in his own terms), and the keepers' drawing.
CALL = (-1.5, -0.7, 1.25)
KEEPERS = [d for d in loft.DRAWINGS if d[0] == "keepers"][0]


def at_mouth(t):
    """How far the seed is still at his mouth, as S05 left it: 1, until he lowers it; then 0."""
    return 1.0 - fx.smooth(t, LOWER, LOWERS)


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

# The set-up of S05, pushing in (s05.hug); and it takes in what he holds: as he lowers the seed
# from his mouth it backs off, OFF, and tips down with it, DOWN, so that through the hug the
# whole capsule is in the picture under his chin (pushed in on his face, it fell out of the
# bottom of the picture, and the hug hugged nothing). As he lifts his head off the glass and turns
# to the window it tips up with him, so that the pane is whole in the picture before it goes;
# and it tips down with him again, CURLS, as he folds over the seed, and up as he runs.
OFF = 0.3                           # metres further back
LOW = 0.12                          # and lower
DOWN = 0.12                         # and how much lower it looks
CURLS = 0.06                        # and lower still, as he curls


def framing(t):
    """How far the camera has backed off and come down (0 to 1), and how much lower it looks
    (metres)."""
    c = CUES
    off = fx.smooth(t, 1.2, 1.3)
    down = DOWN * off + CURLS * fx.smooth(t, c["alarm"] + 0.04, 0.4) * (1.0 - fx.smooth(t, c["blink"] + 0.05, 0.35))
    return off, down


def camera(t):
    cam = s05.hug(t + SINCE)
    off, down = framing(t)
    cam["at"] = tuple(np.array(cam["at"]) + s05.AXIS * OFF * off - np.array([0.0, 0.0, LOW * off]))
    cam["look"] = tuple(np.array(cam["look"]) - np.array([0.0, 0.0, down]))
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

    # How he holds the seed: at his mouth, as S05 left it; lowered, to look at it; folded in his
    # arms against his chest; and, as he runs, clamped there.
    lower = 1.0 - at_mouth(t)
    hug = fx.smooth(t, c["hug"] - 0.02, 0.35)
    clamp = fx.smooth(t, c["exits"] - 0.1, 0.2)
    for side in ("arm_l", "arm_r"):
        a = mf.mix(mf.mix(mf.mix(s05.BITE[side], LOWERED[side], lower), HUG[side], hug), CLAMPED[side], clamp)
        pose[side] = a
    pose["bow"] = 4.0 + 2.0 * lower - 4.0 * hug

    # His mouth open for a bite an inch from the glass, his head bowed into it and his eyes locked
    # on it, as S05 left him; then his mouth closes, slowly, and he swallows nothing. As he lowers
    # it his body turns back to us and his head comes up and round to it, in his paws. From this
    # low camera his eyes alone, turned down to it, seem to look at us: his head does much of the
    # look (s05.gaze), and his eyes the rest.
    near = at_mouth(t)
    closes = fx.smooth(t, c["closes"], 1.0)
    pose["mouth"] = s05.GAPE * (1.0 - closes)
    gulp = mf.kick(t, 2.3, 9.0)
    pose["head_squash"] = 0.04 * gulp
    pose["twist"] = s05.TURNED * near
    seed = np.array(s05.own(0.0, BACK - 0.36, 0.41 - props.GRIP + props.SEED))
    seen = s05.gaze(dict(pose, head_nod=0.0), seed, head=0.6, most=10.0, strong=1.8)
    pose["head_yaw"] = fx.mix(seen["head_yaw"], s05.TO_IT, near)
    pose["head_nod"] = fx.mix(seen["head_nod"], s05.BOWED_IN + 2.0, near) + 2.0 * gulp
    lx, ly = fx.mix(seen["look"], s05.eyes_to(pose, s05.GLASS_BITE, strong=s05.EYES_ON), near)
    pose["head_nod"] -= 9.0 * mf.bump(t, 2.9, 0.45)         # his chin up a little as he gathers it in to him

    # The rumble: his eyes drop from the glass to his belly, and back.
    _add(pose, rumble(t, c["rumble"]))
    flick = mf.hold(t, c["rumble"] + 0.12, c["rumble"] + 0.42, 0.06)
    lx = lx * (1.0 - flick)
    ly = ly * (1.0 - flick) - 3.0 * flick
    pose["head_nod"] += 3.0 * flick                          # his head dips with them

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
    pose["twist"] -= 14.0 * turn
    lx = lx * (1.0 - turn) + window["look"][0] * turn
    ly = ly * (1.0 - turn) + window["look"][1] * turn
    pose["head_nod"] -= 10.0 * mf.bump(t, 5.55, 0.45)        # his head comes up off the glass before it turns

    # The burst: a start, eyes wide, pupils tiny, ears back; then, from the alarm, he folds down
    # over the seed, his body bowed and crouched round it and his head tucked down to it, still
    # three-quarter to us (turned away into profile, it read as a flinch from the window): he
    # covers the seed, not himself. Trembling; his eyes screwed half shut, a wince (shut, they
    # read as asleep).
    scared = fx.smooth(t, c["crack"], 0.06) * (1.0 - fx.smooth(t, c["alarm"] + 0.1, 0.3))
    start = mf.kick(t, c["crack"], 8.0)
    pose["squash"] = -0.04 * start
    pose["head_nod"] -= 10.0 * scared                       # his head jerks back, chin up
    curl = fx.smooth(t, c["alarm"], 0.35) * (1.0 - fx.smooth(t, c["blink"], 0.3))
    pose["bow"] += 16.0 * curl
    pose["crouch"] = 20.0 * curl
    pose["twist"] += 4.0 * curl
    pose["head_nod"] = fx.mix(pose["head_nod"], CURLED[0], curl)
    pose["head_tilt"] = fx.mix(pose["head_tilt"], CURLED[1], curl)
    pose["head_yaw"] = fx.mix(pose["head_yaw"], CURLED[2], curl)
    lx, ly = fx.mix(lx, ON_IT[0], curl), fx.mix(ly, ON_IT[1], curl)
    tremble = curl * 0.6 * math.sin(2 * math.pi * 11.0 * t)
    pose["rock"] += tremble

    # The call: his eyes go to it first, to our left, and his head follows them, fast, so that
    # he crosses the lens and does not stop on it; and he runs.
    eyes_go = fx.smooth(t, c["blink"] - 0.02, 0.08)
    call = fx.smooth(t, c["blink"] + 0.1, 0.16)
    pose["head_yaw"] += -34.0 * call * (1.0 - clamp)
    pose["head_nod"] -= 8.0 * call
    lx = lx * (1.0 - eyes_go) - 1.8 * eyes_go * (1.0 - clamp)
    ly = ly * (1.0 - eyes_go)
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
    pose["mouth"] = s05.GAPE * (1.0 - closes) + 0.12 * wary + 0.4 * scared + 0.08 * curl * (1.0 - call) + 0.2 * call
    # His lids: blinks now and then, shut in a smile in the hug, half open as he eyes his belly;
    # wide open once the pane goes, and as he curls.
    calm = 1.0 - max(scared, curl)
    # Seen from below, eyes turned down look at the lens: his upper lids come down with them, as
    # lids do (S05 leaves them open, on the glass: BLISS is none).
    dreamy = 1.0 - fx.smooth(t, 0.1, 0.4)
    down = 0.3 * max(0.0, -ly) / 3.0 * (1.0 - turn) * (1.0 - call) * (1.0 - dreamy) + 0.25 * flick
    # In the hug they shut as a smile shuts them, from below: drawn down from above as well, the
    # lids drew two lines across each eye, and it read as a squint.
    smile = on * (1.0 - gone)
    lid = calm * (1.0 - smile) * max(moves.blinks(t + SINCE, seed=11), 0.5 * sly, down, 0.1 * dreamy)
    (lu, ll), (ru, rl) = pose.get("eyes", ((0.0, 0.0), (0.0, 0.0)))
    low = max(smile, s05.BLISS * dreamy)
    pose["eyes"] = ((max(lu, lid) * (1.0 - smile), max(ll, low)), (max(ru, lid) * (1.0 - smile), max(rl, low)))
    wince = curl * (1.0 - call)
    (lu, ll), (ru, rl) = pose["eyes"]
    pose["eyes"] = ((max(lu, 0.3 * wince), max(ll, 0.05 * wince)), (max(ru, 0.3 * wince), max(rl, 0.05 * wince)))
    pose["pupil"] = fx.mix(pose.get("pupil", 1.0), 0.9, wince)     # big enough to be seen to look at it
    back_ears = 22.0 * max(scared, curl)
    _add(pose, dict(ears=((ears + 8.0 * back_ears / 22.0, ears + back_ears), (ears + 8.0 * back_ears / 22.0, ears + back_ears))))
    return pose


def _add(pose, more):
    return s05._add(pose, more)


# ---------------------------------------------------------------- the stage

def keepers_flat(stage):
    """The keepers' drawing, as a flat of its own, to tumble past the lens: the one on the
    wall is hidden (it hangs behind the camera, for this set-up). It is lit by the room, as
    paper is (glowing, it looked pasted on), and its greens are made brown (unripe)."""
    name, _, _, wide, _ = KEEPERS
    flat = stage.picture("choice_keepers", pictures.made(name), at=(0.0, 0.0, -60.0), wide=wide, turn=(0.0, 0.0, 0.0), glows=0.05)
    flat.visible_shadow = False
    unripe(flat)
    return flat


# Green is the seed's, and only the seed's: the crayon grass the keepers stand on, and their
# bolted friend, are made this dull brown here, as dull as the rest of the drawing.
BROWN = "#6e5a43"


def unripe(thing, hue=BROWN):
    """A picture's greens (its crayon's hues from yellow-green to blue-green, where they are
    strong) made `hue`, in its material's nodes."""
    from kit.stage import colour
    tree = thing.active_material.node_tree
    paper = tree.nodes["Picture"]
    to = [link.to_socket for link in tree.links if link.from_node == paper and link.from_socket.name == "Color"]
    split = tree.nodes.new("ShaderNodeSeparateColor")
    split.mode = "HSV"
    tree.links.new(paper.outputs["Color"], split.inputs["Color"])
    off = tree.nodes.new("ShaderNodeMath")
    off.operation = "SUBTRACT"
    off.inputs[1].default_value = 0.36
    tree.links.new(split.outputs[0], off.inputs[0])
    far = tree.nodes.new("ShaderNodeMath")
    far.operation = "ABSOLUTE"
    tree.links.new(off.outputs[0], far.inputs[0])
    by_hue = tree.nodes.new("ShaderNodeMapRange")
    by_hue.inputs["From Min"].default_value, by_hue.inputs["From Max"].default_value = 0.07, 0.15
    by_hue.inputs["To Min"].default_value, by_hue.inputs["To Max"].default_value = 1.0, 0.0
    tree.links.new(far.outputs[0], by_hue.inputs["Value"])
    by_strength = tree.nodes.new("ShaderNodeMapRange")
    by_strength.inputs["From Min"].default_value, by_strength.inputs["From Max"].default_value = 0.18, 0.35
    tree.links.new(split.outputs[1], by_strength.inputs["Value"])
    green = tree.nodes.new("ShaderNodeMath")
    green.operation = "MULTIPLY"
    tree.links.new(by_hue.outputs[0], green.inputs[0])
    tree.links.new(by_strength.outputs[0], green.inputs[1])
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    tree.links.new(green.outputs[0], mix.inputs[0])
    tree.links.new(paper.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = colour(hue)
    for socket in to:
        tree.links.new(mix.outputs[2], socket)


def fly_keepers(stage, t):
    """The keepers' drawing, torn loose behind the camera, tumbling past the lens face to us
    (f166-174), and off through the room to the broken corner."""
    flat = stage.kept["choice"]["keepers"]
    s = (t - TEARS[0]) / FLIES
    if s <= 0.0 or s >= 1.0:
        stage.hide(flat, True)
        return
    eye = stage.eye.matrix_world
    at = np.array(eye.translation)
    right, up, ahead = np.array(eye.col[0][:3]), np.array(eye.col[1][:3]), -np.array(eye.col[2][:3])
    # From under the lens, on our left, it swoops past close; at READ (f173) it is a metre off,
    # left of the middle and square on, so that all six of them are seen, and he is seen curled
    # over the seed beside it, not covered by it; then it goes away up to the left, towards the
    # broken corner, after the air. Ahead, right and up of the lens, at s = 0, 0.4, 0.7 and 1.
    way = ((0.1, -0.3, -0.35), (1.1, -0.42, 0.04), (1.5, -0.8, 0.6), (2.8, -1.4, 1.5))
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


# The capsule's table, lower still than S05 has it: the camera looks lower here, and it is
# out of the picture.
TABLE_TOP = 0.2
# The pane's burst throws a cold white flash on him, from its side: so strong, for so many frames.
# It comes in where the pane is seen, at the broken corner (FLASH_AT: in the gap over its ragged
# edge, inside the wall's line; outside it, the planks hid him from it, and only their edges lit
# up), from behind him and above, along the way he looks to the window, at his head (FLASH_LOOK).
FLASH, FLASH_FOR, FLASH_HUE = 600.0, 2.5, "#e2ecff"
FLASH_AT, FLASH_LOOK = (2.5, 2.35, 1.65), (2.12, 1.38, 0.88)
# Of the pane's pieces, so many fly in at the room, past the lens (the rest are thrown out into
# the dark, as the set throws them): glass breaking reads as glass coming at us. And the jet of
# air out of the hole is thicker than the set's, and is thrown up the pane, RISES metres a second
# (the way the picture's up is, there): thrown only out, away from us, it stayed in the ring. It is
# thickest as the pane goes, and from a quarter of a second after it thins by JET_FADES over JET_FADE
# seconds, so that once he curls it is not brighter than he is.
SPRAY = 0.3
JET_SIZE, JET_THICK = 1.1, 1.2
RISES = (2.0, 3.0)
JET_FADES, JET_FADE = 0.5, 0.8


def burst_at_us(stage):
    """For dress(), after s05.cheat_pane: some of the pane's shards thrown in at the room, past the
    lens, and its jet made thicker and rising up out of the ring."""
    kept = stage.kept["set"]
    s, j = kept["shards"], kept["jets"]
    rng = np.random.default_rng(41)
    m = len(s["life"])
    eye = np.array(camera(CUES["crack"])["at"])
    toward = rng.uniform(size=m) < SPRAY
    aim = eye + rng.normal(0.0, 1.0, (m, 3)) * np.array([1.2, 1.2, 0.7])
    way = aim - s["middle"]
    far = np.linalg.norm(way, axis=1)
    speed = rng.uniform(9.0, 14.0, m)
    s["throw"] = np.where(toward[:, None], way / far[:, None] * speed[:, None], s["throw"])
    s["life"] = np.where(toward, 0.85 * far / speed, s["life"])
    n = len(j["size"])
    j["size"] = j["size"] * JET_SIZE
    j["thick"] = j["thick"] * JET_THICK
    j["throw"] = j["throw"] + kept["frame"]["up"][None, :] * rng.uniform(RISES[0], RISES[1], (n, 1))


def lower_table(stage):
    """The capsule's table, squashed down from the deck so that its top is TABLE_TOP high."""
    from mathutils import Matrix
    table = stage.kept["set"]["loft"]["loft_stand"]
    table.matrix_world = Matrix.Diagonal((1.0, 1.0, TABLE_TOP / loft.STAND[2], 1.0)) @ table.matrix_world


def dress(stage):
    kept = stage.kept["set"]
    lower_table(stage)
    s05.cap_ring(stage)
    props.shoot(stage, kept["capsule"])
    stage.hide(kept["drawings"][0][0])
    s05.soften(stage, [thing for thing, _ in kept["drawings"][1:]])
    s05.cheat_pane(stage)
    burst_at_us(stage)
    s05.warm(stage)
    thing = stage.shape("CapsuleThread", np.zeros((3, 3)) + [0.0, 0.0, -60.0], np.array([[0, 1, 2]]), material=stage.thing("LoftJet").active_material)
    thing.visible_shadow = False
    call = loft._unseen(stage.spot(at=tuple(s05.own(*CALL)), look=tuple(eyes(CUES["blink"])), strength=0.0, colour=world.CYAN, cone=30.0,
                                   edge=0.7, size=0.2, name="ChoiceCall"))
    flash = loft._unseen(stage.spot(at=FLASH_AT, look=FLASH_LOOK, strength=0.0, colour=FLASH_HUE, cone=60.0, edge=0.7, size=0.15, name="ChoiceFlash"))
    stage.kept["choice"] = dict(keepers=keepers_flat(stage), call=call, flash=flash, jet=kept["jets"]["thick"].copy())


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
    degrees = s05.swing(tau) + sway + lurch
    s05.lantern(stage, burns, degrees)
    burns *= s05.swung(stage, degrees)                      # its gold sliding over him, and waxing and waning, as it swings
    since = (t - c["crack"]) * 24.0
    stage.lit(stage.kept["choice"]["flash"], FLASH * math.exp(-since / FLASH_FOR) if since >= 0.0 else 0.0)

    # The pane: its cracks creep out from "creak" to "crack", and it bursts; the alarm.
    spread = fx.smooth(t, c["creak"], c["crack"] - c["creak"])
    loft.crack(stage, 0.3 + 0.7 * spread)
    s05.cracks(stage, spread)                               # and they glow brighter as they spread
    kept["jets"]["thick"] = stage.kept["choice"]["jet"] * (1.0 - JET_FADES * fx.smooth(t, c["crack"] + 0.25, JET_FADE))
    loft.burst(stage, t - c["crack"])
    loft.alarm(stage, t - c["alarm"])
    if t < c["alarm"]:
        loft._air(stage, hue=s05.SLATE)                     # the gaps dim until the alarm turns the air red
    s05.light(stage, burns, alarm_on=t >= c["alarm"])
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
    s05.to_mouth(stage, capsule, at_mouth(t))              # at his mouth, tipped away, as S05 left it; then upright, in his paws
    props.frost(stage, capsule, k=0.18)
    props.readout(stage, capsule, k=1.0)
    beats = sum(mf.bump(t, at - 0.04, 0.2) + 0.7 * mf.bump(t, at + 0.22, 0.2) for at in HEARTS)
    # (dimmed as he curls round it, not put out: a sliver of green between his paws)
    glows = 2.0 + 0.2 * mf.hold(t, c["hug"], c["sway"], 0.5) + 0.4 * beats - 0.6 * fx.smooth(t, c["alarm"], 0.5)
    props.glow(stage, capsule, k=glows)
    s05.seed_lamp(stage, capsule, glows)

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
    stage.lit(call, 560.0 * on)
    s05.wet(stage, act(t))
