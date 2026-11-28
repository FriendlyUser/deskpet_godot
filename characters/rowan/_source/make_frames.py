#!/usr/bin/env python3
"""Draws Rowan, the hooded swordsman, and builds every animation in the pack.

    python3 make_frames.py             # writes the clips and character.json into the pack
    python3 make_frames.py --sheet     # also saves sheet.png, every frame on one page
    python3 make_frames.py idle walk   # only rebuilds the clips named
    python3 make_frames.py --preview   # only draws preview.png: a few poses side by side
    python3 make_frames.py --showcase  # draws docs/rowan.png from the sheets in the pack

Rowan's look follows an AI-generated reference picture supplied by the project's author. No pixel of that
picture is used and it is not in the repository: every frame is drawn here from shapes, with
the drawing kit in characters/_chibi. He is a chibi swordsman with a large head: a wine-red
hood worn up, with a small point at the back, over dark navy hair in layered bangs with pale
blue shine; big amber eyes, pink cheeks and a wide toothy grin; a wine-red tunic under a dark
jerkin with pale piping, small steel shoulder plates, leather straps crossed on his chest, a
belt with a silver buckle and a pouch; a long black cape lined in charcoal; a black fingerless
glove and a forearm wrapped in leather straps on his sword arm; grey trousers and dark boots
with turned-down cuffs. He holds a broad straight sword up high, his other hand on his hip.

Each clip is a small function of time that returns a pose. His sword hand goes where the clip
says and his arm follows it, so the sword never leaves his hand. His cape, the point of his
hood, the tufts of his hair and his pouch hang on springs: when he hops, spins or swings they
are left behind, swing back and settle. The fastest frames of a swing leave a trail of light
behind the blade.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent / "_chibi"))

import chibi as k  # noqa: E402
from chibi import (bend, blink, bump, burst, capsule, ease, move, oval, point, ribbon,  # noqa: E402
                   shift, smooth, soften, spline, stretch, turn)

# ---------------------------------------------------------------- colours
# Each colour is a Tone from the kit: the colour itself and the colours it goes in shadow,
# in deep shadow, in the light, along the rim of light, and its edge. His edges are all
# nearly black, for the bold outline of the reference.

INK = (26, 20, 34)

k.configure(box=(-400, -640, 400, 70), ink=INK, line=3.3, out=0.8)

T = k.Tone
SKIN = T((255, 228, 206), shadow=(247, 192, 172), deep=(228, 150, 142), light=(255, 244, 230), rim=(255, 238, 228),
         edge=(112, 52, 52))
ON_SKIN = (238, 176, 180)                  # what a shadow cast on his skin multiplies it by
HOOD = T((136, 40, 62), shadow=(94, 24, 52), deep=(64, 14, 42), light=(182, 72, 90), rim=(218, 124, 136),
         edge=(40, 10, 28))
HOOD_IN = T((72, 18, 42), shadow=(50, 10, 32), edge=(34, 8, 24))        # the inside of the hood, round his face
HAIR = T((48, 54, 114), shadow=(30, 32, 78), deep=(20, 20, 54), light=(88, 102, 180), rim=(134, 148, 224),
         edge=(14, 12, 38))
SHINE = (164, 178, 240)                    # the pale blue streaks of light on his hair
TUNIC = T((150, 44, 62), shadow=(104, 26, 52), deep=(72, 16, 42), light=(194, 78, 92), rim=(224, 130, 140),
          edge=(44, 10, 28))
VEST = T((60, 58, 72), shadow=(40, 38, 52), deep=(27, 25, 38), light=(100, 100, 124), rim=(134, 136, 166),
         edge=(18, 16, 26))
PIPING = (208, 206, 222)
PLATE = T((182, 188, 204), shadow=(114, 120, 146), deep=(78, 82, 110), light=(248, 250, 255), rim=(228, 238, 255),
          edge=(32, 32, 48))
LEATHER = T((146, 92, 56), shadow=(106, 60, 44), deep=(76, 40, 34), light=(200, 148, 100), rim=(226, 186, 150),
            edge=(46, 24, 22))
CAPE = T((42, 40, 54), shadow=(27, 25, 38), deep=(18, 16, 27), light=(76, 76, 100), rim=(116, 118, 154),
         edge=(13, 11, 20))
LINING = T((82, 80, 96), shadow=(58, 56, 72), deep=(42, 40, 56), light=(114, 114, 136), rim=(140, 142, 170),
           edge=(18, 16, 26))
GLOVE = T((46, 44, 58), shadow=(29, 27, 40), deep=(19, 17, 28), light=(92, 92, 116), rim=(124, 126, 156),
          edge=(13, 11, 20))
TROUSERS = T((116, 116, 132), shadow=(80, 80, 104), deep=(58, 58, 82), light=(160, 162, 180), rim=(190, 196, 220),
             edge=(26, 26, 40))
BOOT = T((68, 64, 78), shadow=(46, 42, 58), deep=(31, 29, 42), light=(120, 118, 142), rim=(146, 148, 178),
         edge=(17, 15, 24))
CUFF = T((94, 90, 106), shadow=(66, 62, 80), deep=(46, 44, 60), light=(144, 142, 164), rim=(168, 170, 198),
         edge=(20, 18, 28))
BLADE = T((212, 220, 234), shadow=(150, 162, 190), deep=(106, 116, 152), light=(250, 252, 255), rim=(232, 242, 255),
          edge=(28, 28, 46))
FULLER = (128, 138, 170)                   # the groove down the middle of the blade
GUARD = T((52, 50, 64), shadow=(33, 31, 45), deep=(22, 20, 32), light=(110, 110, 138), rim=(144, 146, 178),
          edge=(13, 11, 21))
GOLD = T((242, 190, 72), shadow=(206, 134, 48), deep=(162, 94, 38), light=(255, 240, 172), rim=(255, 246, 212),
         edge=(84, 46, 20))
GRIP = T((130, 80, 50), shadow=(94, 54, 40), deep=(68, 36, 30), light=(184, 132, 92), edge=(42, 22, 20))
TRAIL = (176, 212, 255)                    # the light a fast swing leaves behind the blade
WIND = (214, 236, 255)

FACE = k.Face(eye_x=36.0, eye_y=26.0, eye_rx=18.5, eye_ry=24.0, turned=5.0, mouth_y=61.0, brow_y=-10.0,
              blush=(54.0, 53.0, 12.0, 6.0), skin=SKIN.base, skin_shadow=SKIN.shadow,
              iris=((172, 88, 16), (255, 206, 92)), glint=(255, 238, 176), pupil=(84, 40, 14), lash=(24, 18, 34),
              cheek=(255, 124, 118), brow=(16, 14, 40), mouth_in=(150, 44, 54), tongue=(240, 128, 130), flicks=1)

# ---------------------------------------------------------------- his shape
# Standing, in units: the floor is y = 0, and he is about 370 units tall to the top of his
# hood (the point of his sword, held up, is a little higher). His head is more than half of
# that. He faces right; his sword arm is the one on the left of the picture.

HEAD = (2.0, -254.0)
NECK_Y = -168.0
SHOULDER_Y = -156.0
SHOULDER_X = 35.0
WAIST_Y = -108.0
HIP_Y = -78.0
HIP_X = 21.0
ANKLE = (25.0, -24.0)                   # where an ankle is, standing (the other one mirrors it)
THIGH = SHIN = 27.2
UPPER, FORE, HAND_R = 39.0, 41.0, 11.5
CROUCH = 34.0
SEAT = 54.0

OPEN, HAPPY, WIDE, CLOSED, NARROW = ("open", "open"), ("happy", "happy"), ("wide", "wide"), ("closed", "closed"), \
    ("narrow", "narrow")

REST_SWORD = (-96.0, -203.0, -115.0)   # sword hand (body units) and the blade's angle: held up high, as in the reference
REST_OFF = (41.0, -110.0)              # the other hand: a fist on his hip

DEFAULT = dict(eyes=OPEN, look=(0.0, 0.0), mouth="grin", open=1.0, brows="cocky", blush=0.8,
               tilt=0.0, nod=0.0, sway=0.0,
               sword=REST_SWORD,                       # hand x, y (body units) and the blade's angle (0 points right, -90 up)
               layer="front",                          # the sword: "back" (behind his body), "mid" (behind his head), "front"
               elbow=-1.0,                             # which way the sword arm's elbow bends (-1 to 1; between, the arm is foreshortened)
               glow=0.0,                               # how brightly the blade shines
               trail=(),                               # where the sword has just been (hand x, y, angle), oldest first: drawn as a smear
               off=REST_OFF, off_elbow=-1.0,           # where the other hand is, and its elbow
               off_over=False, rag=False,              # that arm drawn over the sword (polishing it), a cloth in its hand
               legs=((0.0, 0.0), (0.0, 0.0)),          # each leg: how far it swings (degrees) and how high the foot lifts
               feet="out",                             # toes turned "out" (standing) or both pointing "ahead" (walking)
               crouch=0.0, seated=False,
               spin=0.0, smear=0.0,                    # degrees turned round (0 faces us), and the blur of a fast turn
               flare=0.0,                              # how far his cape is thrown out (a spin, a fall)
               cape=(0.0, 0.0), hoodtip=(0.0, 0.0), hair=(0.0, 0.0), pouch=(0.0, 0.0),  # spring offsets (set by `animate`)
               fx=(), fx_back=(),
               squash=0.0, lean=0.0, dx=0.0, dy=0.0)


# ---------------------------------------------------------------- the rig

def turned(pose):
    """How wide he is drawn as he turns round: 1 facing us, -1 facing away. Side on he still has
    some thickness."""
    c = math.cos(math.radians(pose["spin"]))
    return math.copysign(max(abs(c), 0.45), c)


def whole(pose, flat=True):
    """The move for the whole figure. With `flat` False it leaves out the squeeze of a turn."""
    wide = (1 + 0.6 * pose["squash"]) * (turned(pose) if flat else 1.0)
    return shift(pose["dx"], pose["dy"]) @ turn(pose["lean"]) @ stretch(wide, 1 - pose["squash"])


def hips_drop(pose):
    return SEAT if pose["seated"] else CROUCH * pose["crouch"]


def body(pose, flat=True):
    return whole(pose, flat) @ shift(0, hips_drop(pose)) @ turn(pose["sway"], about=(0, WAIST_Y))


def head(pose):
    m = body(pose) @ turn(pose["tilt"], about=(0, NECK_Y)) @ shift(HEAD[0], HEAD[1] + pose["nod"])
    if pose["spin"]:
        # a head is round: turning, it narrows less than his body does
        m = m @ stretch(max(abs(math.cos(math.radians(pose["spin"]))), 0.66) / abs(turned(pose)), 1)
    return m


def facing_away(pose):
    return math.cos(math.radians(pose["spin"])) < 0


def reach(shoulder, target, upper, fore, bend_side):
    """Where the elbow and the hand go for an arm (or a leg) from `shoulder` to reach `target`,
    or as near as it can get. `bend_side` says which side of the line between them the elbow
    is on (1 or -1); between the two the limb is foreshortened, as if it pointed at us, so a
    swing can pass from one to the other without a jump."""
    s = np.asarray(shoulder, float)
    d = np.asarray(target, float) - s
    far = float(np.hypot(*d))
    along = d / max(far, 1e-6)
    far = min(max(far, abs(upper - fore) + 1e-3), upper + fore - 1e-3)
    foot = (upper * upper - fore * fore + far * far) / (2 * far)
    rise = math.sqrt(max(upper * upper - foot * foot, 0.0))
    elbow = s + along * foot + np.array([-along[1], along[0]]) * rise * bend_side
    return elbow, s + along * far


def sword_arm(pose):
    """The sword arm's shoulder, elbow and hand, in body units."""
    shoulder = (-SHOULDER_X, SHOULDER_Y)
    x, y, _ = pose["sword"]
    if pose["spin"]:
        # his hand goes round with the turn, though his body never gets thinner than side on
        x = x * math.cos(math.radians(pose["spin"])) / turned(pose)
    elbow, hand = reach(shoulder, (x, y), UPPER, FORE, pose["elbow"])
    return np.asarray(shoulder), elbow, hand


def sword_m(pose):
    """The move for the sword: its grip is in his hand, wherever his arm could reach."""
    _, _, hand = sword_arm(pose)
    at = point(body(pose), hand)
    lean = pose["lean"] + pose["sway"]
    if pose["spin"]:
        return shift(*at) @ stretch(math.cos(math.radians(pose["spin"])), 1) @ turn(pose["sword"][2] + lean)
    return shift(*at) @ turn(pose["sword"][2] + lean)


# ---------------------------------------------------------------- parts

def unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.hypot(*v)), 1e-9)


def offset_line(points, by):
    """A line moved `by` units to one side of itself (to the left of the way it runs)."""
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return p + n * by


def path(*runs, n=8):
    """A shape made of smooth runs that meet at sharp corners: each run is a list of points,
    and ends where the next one starts (the last ends where the first starts)."""
    return np.concatenate([spline(run, closed=False, n=n)[:-1] for run in runs])


def lock(root_a, root_b, tip, belly=0.0, n=7):
    """A lock of hair: from its two roots it narrows to a sharp point at `tip`, bowing
    `belly` units to one side on the way."""
    a, b, t = np.asarray(root_a, float), np.asarray(root_b, float), np.asarray(tip, float)
    mid = (a + b) / 2
    run = t - mid
    across = np.array([-run[1], run[0]]) / max(float(np.hypot(*run)), 1e-6)
    return path([a, a + (t - a) * 0.55 + across * belly, t], [t, b + (t - b) * 0.5 + across * belly * 0.8, b], [b, a], n=n)


def head_shape():
    return spline([(2, -80), (50, -66), (72, -24), (76, 20), (69, 52), (47, 79), (8, 93), (-34, 81), (-59, 55),
                   (-70, 20), (-70, -24), (-50, -66)], n=10)


HOOD_TIP = (-133.0, -76.0)              # the point at the back of his hood (head units)


def hood_outline(pose):
    """The outside of his hood, from under his chin up the back to its point, and over the
    top down the front."""
    ox, oy = pose["hoodtip"]
    tx, ty = HOOD_TIP[0] + ox, HOOD_TIP[1] + oy
    return path([(2, 111), (-40, 103), (-77, 81), (-101, 44), (-112, 2), (-110 + 0.2 * ox, -40 + 0.2 * oy),
                 (-118 + 0.6 * ox, -62 + 0.6 * oy), (tx, ty)],
                [(tx, ty), (-112 + 0.5 * ox, -84 + 0.5 * oy), (-92 + 0.15 * ox, -94 + 0.15 * oy), (-62, -110), (-8, -120),
                 (44, -108), (76, -73), (90, -24), (90, 22), (81, 62), (58, 93), (30, 107), (2, 111)], n=8)


def hood_opening():
    """The edge of the hood round his face."""
    return spline([(4, 101), (-26, 93), (-52, 73), (-68, 40), (-76, 0), (-67, -44), (-38, -72), (2, -83), (44, -71),
                   (70, -38), (79, 5), (76, 40), (62, 72), (34, 94)], n=8)


def hood_ring(pose):
    """The hood as one shape with his face showing through: its outside, and the edge of the
    opening the other way round. The join is under his chin, behind the cowl."""
    outer, inner = hood_outline(pose), hood_opening()
    return np.vstack([outer, outer[:1], inner[:1], inner[::-1]])


def hair_shape():
    """His hair inside the hood: a dome, and layered bangs falling in points over his brow,
    longest between his eyes and at the sides of his face."""
    tips = [(-66, 50), (-58, 4), (-50, 20), (-43, -15), (-25, 5), (-15, -19), (-4, 15), (1, -13), (9, 26), (15, -15),
            (31, 6), (41, -19), (57, 12), (65, -3), (75, 46)]
    dome = [(84, 6), (82, -28), (66, -62), (38, -82), (2, -90), (-36, -82), (-64, -60), (-78, -26), (-78, 8)]
    cuts = [2 if i % 2 == 0 else 7 for i in range(len(tips))] + [10] * len(dome)
    return soften(tips + dome, cuts, n=6)


# locks laid over the rest, each with its own edge, for the layers: (root, root, tip, belly)
LOCKS = [((-8, -60), (26, -66), (-27, 7), 9.0), ((-4, -52), (20, -50), (9, 27), -3.0), ((14, -62), (48, -52), (57, 13), -9.0),
         ((-52, -40), (-30, -58), (-51, 21), 5.0)]
# the tufts that flick out over the hood at each side of his face: (root, root, tip)
TUFTS = [((-70, -24), (-66, 2), (-93, -18)), ((-68, -4), (-62, 18), (-84, 9)),
         ((72, -28), (74, -4), (103, -22)), ((74, -8), (70, 14), (93, 3))]


def cowl_shape():
    """The hood's cowl, lying in a roll on his chest and shoulders under his chin (body units)."""
    return spline([(-50, -172), (-28, -160), (4, -155), (36, -160), (54, -173), (52, -160), (34, -146), (4, -139),
                   (-28, -146), (-50, -160)], n=6)


def tunic_shape():
    return soften([(-35, -168), (35, -168), (33, -118), (46, -73), (18, -70), (-18, -70), (-46, -73), (-33, -118)],
                  [10, 10, 6, 5, 3, 3, 5, 6], n=6)


def vest_shape():
    """The dark jerkin: a panel down his front, to a point below his belt."""
    return soften([(-18, -170), (18, -170), (21, -116), (18, -66), (0, -57), (-18, -66), (-21, -116)],
                  [4, 4, 3, 4, 3, 4, 3], n=5)


def leg_points(pose, side):
    """A leg's hip, knee and ankle, in the units of the whole figure. Standing, the leg is
    straight; crouching, the knee goes out to the side."""
    i = 0 if side < 0 else 1
    drop = hips_drop(pose)
    swing, lift = pose["legs"][i]
    hip = np.array([side * HIP_X, HIP_Y + drop])
    rest = np.array([side * ANKLE[0], ANKLE[1]])
    length = float(np.hypot(*(rest - np.array([side * HIP_X, HIP_Y]))))
    a = math.radians(swing)
    # a foot stays on the floor unless it is lifted, however far the leg swings
    ankle = np.array([rest[0] - length * math.sin(a), ANKLE[1] - lift]) if swing or lift else rest
    far = float(np.hypot(*(ankle - hip)))
    each = max(THIGH, far / 2 + 0.01)                        # (a leg at full stretch gives a little)
    knee, ankle = reach(hip, ankle, each, each, -side if pose["feet"] == "out" else -1.0)
    return hip, knee, ankle


def boot_shapes(ankle, angle, flip=1):
    """A boot round the ankle at `ankle` (toe to the right, or the left with flip -1): its
    move, the boot and its turned-down cuff."""
    m = shift(*ankle) @ turn(angle) @ stretch(flip, 1)
    boot = soften([(-14, -10), (14, -10), (15, 7), (28, 10), (35, 18), (32, 24), (-16, 24), (-16, 10)],
                  [4, 4, 6, 9, 8, 4, 5, 5], n=6)
    cuff = soften([(-18, -19), (12, -19), (20, -14), (19, -3), (-19, -3)], [3, 3, 3, 5, 5], n=4)
    return m, move(m, boot), move(m, cuff)


CAPE_ROOT = (0.0, -166.0)
CAPE_LEFT = [(-28, -170), (-50, -144), (-76, -100), (-98, -60), (-112, -27)]
CAPE_RIGHT = [(84, -33), (78, -66), (64, -106), (46, -142), (28, -170)]
CAPE_HEM = [(-112, -27), (-90, -41), (-68, -25), (-42, -39), (-14, -27), (12, -39), (38, -27), (60, -41), (84, -33)]


def cape_shapes(pose):
    """His cape, in body units: its outline, and the lines its folds run along. It hangs from
    his shoulders; its hem is swung by the spring offset `cape`, thrown out by `flare`, and
    pools on the floor when he sits."""
    floor = -hips_drop(pose) - 2.0
    off = pose["cape"]
    flare = pose["flare"]
    cycles = max(1, round(pose.get("loop", 2.0) / 2.0))
    beat = 2 * math.pi * cycles * pose.get("tick", 0.0) / max(pose.get("loop", 2.0), 1e-6)

    room = min(1.0, (floor - 3.0 - CAPE_ROOT[1]) / 139.0)        # less than 1 when the floor is nearer than its hem

    def hang(points, ripple=0.0):
        p = np.asarray(points, float).copy()
        depth = np.clip((p[:, 1] - CAPE_ROOT[1]) / 140.0, 0, 1.2)
        p[:, 1] = CAPE_ROOT[1] + (p[:, 1] - CAPE_ROOT[1]) * room  # gathered up on the floor, it spreads
        p[:, 0] *= 1 + 0.9 * (1 - room) * depth
        p[:, 0] += ripple * np.sin(beat + p[:, 0] * 0.05) * depth
        p[:, 0] *= 1 + (0.55 * flare + max(0.0, -off[1]) / 160.0) * depth
        p[:, 1] -= 34 * flare * depth ** 2
        p = bend(p, CAPE_ROOT, off, 140.0)
        under = np.maximum(p[:, 1] - floor, 0)              # what would be below the floor spreads out on it
        p[:, 0] += np.sign(p[:, 0]) * under * 0.9
        p[:, 1] = np.minimum(p[:, 1], floor - 0.25 * np.minimum(under, 8))
        return p

    left, right, hem = hang(CAPE_LEFT), hang(CAPE_RIGHT), hang(CAPE_HEM, ripple=3.0)
    outline = np.concatenate([spline(left, closed=False, n=6)[:-1],
                              soften(hem, [1.5 if i % 2 == 0 else 9 for i in range(len(hem))], n=5),
                              spline(right, closed=False, n=6)[1:]])
    folds = []
    for i in (1, 3, 5, 7):                                   # a fold runs up from each dip of the hem
        top = (hem[i][0] * 0.3, CAPE_ROOT[1] + 26)
        folds.append(spline([hem[i] + (0, -3), ((hem[i][0] + top[0]) / 2 + off[0] * 0.2, (hem[i][1] + top[1]) / 2), top],
                            closed=False, n=6))
    return outline, hem, folds


def sword_point(pose, along, across=0.0):
    """A point on the sword, in the units of the picture."""
    return point(sword_m(pose), (along, across))


BLADE_FROM, BLADE_TO = 34.0, 208.0       # along the sword from his hand: where the blade starts, and its point


# ---------------------------------------------------------------- drawing

def crisp(c, shapes, tone, line=None, **kw):
    """A part painted the way most of him is: a clear band of shadow with a nearly hard edge."""
    opts = dict(form=0.3, cel=1.0, core=0.35, rim=0.9, weight=0.8, soft=0.35)
    opts.update(kw)
    c.paint(shapes, tone, line=line, **opts)


def metal(c, shapes, tone=PLATE, line=None, **kw):
    """Polished steel: a strong gradient, crisp shadow and a bright rim."""
    opts = dict(form=0.55, cel=0.9, core=0.5, rim=1.0, soft=0.25)
    opts.update(kw)
    c.paint(shapes, tone, line=line, **opts)


def band(c, m, a, b, width, tone, clip=None, line=1.4):
    """A strap from a to b: its edge, then its colour, kept inside `clip`."""
    c.over([move(m, ribbon([a, b], width + 2 * line))], tone.edge, clip=clip)
    c.over([move(m, ribbon([a, b], width))], tone.base, clip=clip)
    c.over([move(m, ribbon(offset_line([a, b], -width * 0.25), width * 0.3))], tone.light, alpha=0.6, clip=clip)


def draw_cape(c, pose, back=False):
    """The cape. From the front its charcoal lining shows behind him, the black outside
    turning forward at each edge; from behind it is all outside, and covers him."""
    m = body(pose)
    outline, hem, folds = cape_shapes(pose)
    shape = move(m, outline)
    crisp(c, [shape], CAPE, form=0.25, cel=0.8, core=0.3, rim=1.2)
    inside = [k.inset(shape, k.LINE)]
    if back:
        for f in folds:
            c.taper(move(m, f), 2.6, 0.6, CAPE.deep, alpha=0.9, clip=inside)
            c.taper(move(m, f + (-4.5, 0)), 1.6, 0.4, CAPE.light, alpha=0.7, clip=inside)
        collar = move(m, spline([(-34, -172), (0, -180), (34, -172), (30, -158), (0, -152), (-30, -158)], n=6))
        crisp(c, [collar], CAPE, line=2.6, rim=0.6)
        return
    # the lining: everything but a band down each edge
    top = np.array(CAPE_ROOT) + (0, 2)
    lining = np.concatenate([[top + (-14, 0)], hem[1:-1] + np.array([(8, 0)] + [(0, 0)] * (len(hem) - 4) + [(-8, 0)]),
                             [top + (14, 0)]])
    lining = np.concatenate([lining[:1], soften(lining[1:-1], [1.5 if i % 2 else 9 for i in range(len(lining) - 2)], n=5),
                             lining[-1:]])
    c.over([move(m, lining)], LINING.base, clip=inside)
    c.darken([move(m, oval(0, -150, 70, 96))], (170, 160, 196), alpha=0.9, blur=14.0, clip=[move(m, lining)])
    for f in folds:
        c.taper(move(m, f), 2.4, 0.6, LINING.deep, alpha=0.9, clip=inside)
    for edge in (lining[:2], lining[-2:]):
        c.stroke(move(m, edge), 1.6, CAPE.edge, alpha=0.9)


def draw_legs(c, pose):
    m = whole(pose)
    if pose["seated"]:
        # cross-legged: knees out, boots tucked in front
        drop = hips_drop(pose)
        legs = [((16, HIP_Y + drop), (58, -24), (-10, -15), -1), ((-16, HIP_Y + drop), (-58, -24), (14, -19), 1)]
        for hip, knee, ankle, flip in legs:
            crisp(c, [move(m, capsule(hip, knee, 16, 15)), move(m, capsule(knee, ankle, 15, 13.5))], TROUSERS)
            c.darken([move(m, oval(knee[0] * 0.8, knee[1] + 2, 9, 6))], (180, 170, 204), alpha=0.6, blur=2.0)
            draw_boot(c, m, ankle, 0.0, flip)
        return
    for side in (-1, 1):
        hip, knee, ankle = leg_points(pose, side)
        thigh, shin = move(m, capsule(hip, knee, 16.5, 15.5)), move(m, capsule(knee, ankle, 15.5, 14))
        crisp(c, [thigh, shin], TROUSERS)
        # a crease where the trouser leg bags over the boot
        c.taper(move(m, [ankle + (-10, -22), ankle + (0, -19), ankle + (10, -22)]), 0.6, 0.6, TROUSERS.deep, mid=1.8, alpha=0.85)
        swing = pose["legs"][0 if side < 0 else 1][0]
        flip = side if pose["feet"] == "out" else 1
        draw_boot(c, m, ankle, -0.5 * swing * (1 if pose["feet"] != "out" else -side), flip)


def draw_boot(c, m, ankle, angle, flip=1):
    bm, boot, cuff = boot_shapes(ankle, angle, flip)
    bm = m @ bm
    boot, cuff = move(m, boot), move(m, cuff)
    crisp(c, [boot], BOOT, core=0.3)
    inside = [k.inset(boot, 2.6)]
    c.over([move(bm, soften([(-18, 19.5), (37, 19.5), (37, 27), (-18, 27)], 1, n=2))], BOOT.deep, clip=inside)   # the sole
    c.soft([move(bm, oval(23, 14.0, 5.6, 2.6, tilt=12))], BOOT.rim, alpha=0.85, blur=0.7, clip=inside)          # shine on the toe
    c.taper(move(bm, [(-9, 6), (0, 9), (9, 7)]), 0.6, 0.6, BOOT.deep, mid=1.6, alpha=0.9)
    crisp(c, [cuff], CUFF, line=2.6, core=0, rim=0.7)
    c.taper(move(bm, [(11, -18), (12, -11), (11, -4)]), 1.6, 0.6, CUFF.edge, alpha=0.85)                            # the cuff's split


def draw_torso(c, pose):
    m = body(pose)
    # the tunic, with pale piping along its hem
    tunic = move(m, tunic_shape())
    crisp(c, [tunic], TUNIC, form=0.35)
    inside = [k.inset(tunic, 2.8)]
    hem = spline([(-44, -78), (-18, -75.5), (0, -75.5), (18, -75.5), (44, -78)], closed=False, n=6)
    c.stroke(move(m, hem), 1.5, PIPING, alpha=0.9)
    for x in (-31, 31):                                          # folds in its skirt
        c.taper(move(m, [(x * 0.92, -103), (x * 1.04, -90), (x * 1.16, -79)]), 0.6, 0.8, TUNIC.deep, mid=2.0, alpha=0.8,
                clip=inside)
    # the jerkin, piped down both edges, with a seam down its middle
    vest = move(m, vest_shape())
    crisp(c, [vest], VEST, line=2.6, form=0.3, core=0.3, rim=0.5)
    for side in (-1, 1):
        edge = [(side * 13.5, -166), (side * 16.5, -116), (side * 14, -68), (side * 1.5, -61.5)]
        c.stroke(move(m, edge), 1.4, PIPING, alpha=0.9)
    c.stroke(move(m, [(0.5, -160), (0.5, -64)]), 1.0, VEST.deep, alpha=0.9)
    # two leather straps crossed on his chest, one with a buckle
    strap_clip = [k.inset(tunic, 1.4)]
    band(c, m, (30, -170), (-27, -121), 6.0, LEATHER, clip=strap_clip)
    band(c, m, (-30, -170), (27, -121), 6.0, LEATHER, clip=strap_clip)
    buckle = move(m @ shift(14.5, -131.5) @ turn(41), soften([(-4.6, -5), (4.6, -5), (4.6, 5), (-4.6, 5)], 1.5, n=3))
    metal(c, [buckle], line=1.3, core=0, weight=0.3)
    # the belt, its silver buckle, the end of the belt hanging from it, and a pouch on his hip
    belt = move(m, spline([(-36, -118), (0, -116), (36, -118), (36.5, -107), (0, -105), (-36.5, -107)], n=5))
    crisp(c, [belt], LEATHER, line=2.4, core=0, rim=0.6)
    c.stroke(move(m, [(-32, -114.6), (0, -112.8), (32, -114.6)]), 0.9, LEATHER.light, alpha=0.75)
    tail = move(m, soften([(9, -108), (16, -108), (18, -92), (13, -88), (10, -93)], [1, 1, 2, 2, 2], n=3))
    crisp(c, [tail], LEATHER, line=1.8, core=0, rim=0.4, weight=0.3)
    bm = m @ shift(5, -111)
    frame = move(bm, soften([(-8, -8.5), (8, -8.5), (8, 8.5), (-8, 8.5)], 2.5, n=3))
    metal(c, [frame], line=2.0, core=0.3)
    c.over([move(bm, soften([(-3.6, -4.2), (3.8, -4.2), (3.8, 4.2), (-3.6, 4.2)], 1.2, n=3))], LEATHER.shadow)
    c.stroke(move(bm, [(-3.6, 0), (5.5, 0)]), 1.5, PLATE.edge)
    c.over([move(bm, oval(-4.6, -5.2, 1.7, 1.3))], (255, 255, 255), alpha=0.95)
    px, py = pose["pouch"]
    pm = m @ turn(-px * 1.8, about=(-22, -108)) @ shift(0, py * 0.3)
    pouch = move(pm, soften([(-33, -108), (-12, -108), (-10, -87), (-21, -82), (-34, -87)], [3, 3, 7, 7, 7], n=4))
    crisp(c, [pouch], LEATHER, line=2.4, core=0.3, rim=0.6)
    flap = move(pm, spline([(-34, -110), (-11, -110), (-11, -99), (-22, -94), (-34, -99)], n=4))
    crisp(c, [flap], LEATHER, line=2.0, cel=0.5, core=0, rim=0.6, weight=0.3)
    metal(c, [move(pm, oval(-22, -96.5, 2.6, 2.6, n=12))], line=1.1, core=0, weight=0)


def draw_cowl(c, pose):
    """The roll of the hood on his chest, under his chin: it hides where the hood joins."""
    m = body(pose)
    hm = head(pose)
    cowl = move(m, cowl_shape())
    crisp(c, [cowl], HOOD, form=0.3, cel_offset=6.0, core=0.3)
    inside = [k.inset(cowl, 2.6)]
    c.darken([move(hm, oval(6, 96, 46, 15))], (176, 130, 170), alpha=0.9, blur=2.4, clip=inside)   # his chin's shadow
    c.taper(move(m, spline([(-34, -155), (-12, -148), (10, -146)], closed=False, n=6)), 0.5, 0.5, HOOD.deep, mid=1.8,
            alpha=0.85, clip=inside)
    c.taper(move(m, spline([(22, -150), (36, -156), (46, -164)], closed=False, n=6)), 0.5, 0.5, HOOD.deep, mid=1.6,
            alpha=0.85, clip=inside)


def draw_pauldron(c, pose, side):
    """A small steel plate on a shoulder, a second lame showing under it. The sword arm's rides
    higher, with the raised arm."""
    lift = 6.0 if side < 0 else 0.0
    m = body(pose) @ shift(side * 43, SHOULDER_Y - 3 - lift) @ turn(side * 34) @ stretch(side * 0.8, 0.8)
    lame = move(m, spline([(-6, 2), (6, -2), (17, 3), (18, 10), (8, 14), (-4, 11)], n=5))
    metal(c, [lame], line=2.2, core=0.3)
    plate = move(m, spline([(-16, 3), (-13, -7), (-2, -12), (10, -10), (17, -2), (15, 6), (2, 9), (-10, 8)], n=6))
    metal(c, [plate], line=2.6)
    inside = [k.inset(plate, 2.6)]
    c.stroke(move(m, spline([(-11, 4.5), (2, 5.5), (12, 2.5)], closed=False, n=6)), 1.0, PLATE.deep, alpha=0.8)
    shine = oval(-4 * side, -5.5, 5.5, 2.3, tilt=-14 * side)
    c.soft([move(m, shine)], (255, 255, 255), alpha=0.95, blur=0.5, clip=inside)


def draw_arm(c, pose, side):
    """An arm, without its hand: a wine-red sleeve and a black forearm. The sword arm's sleeve
    stops at the elbow, the forearm wrapped round with leather straps; the other is longer."""
    m = body(pose)
    if side < 0:
        shoulder, elbow, hand = sword_arm(pose)
    else:
        shoulder = np.array([SHOULDER_X, SHOULDER_Y])
        elbow, hand = reach(shoulder, pose["off"], UPPER, FORE, pose["off_elbow"])
    crisp(c, [move(m, capsule(shoulder, elbow, 13.5, 12.5))], TUNIC)
    d = unit(hand - elbow)
    p = np.array([-d[1], d[0]])
    wrist = hand - d * 5
    fore = move(m, capsule(elbow, wrist, 12.0, 10.6))
    crisp(c, [fore], GLOVE, rim=1.1)
    inside = [k.inset(fore, 1.6)]
    if side < 0:
        for f in (0.2, 0.42, 0.64, 0.86):                        # the straps wound round it
            at = elbow + (wrist - elbow) * f
            band(c, m, at - p * 14 - d * 3.4, at + p * 14 + d * 3.4, 5.0, LEATHER, clip=inside, line=1.2)
        # the hem of the sleeve, at his elbow
        u = unit(elbow - shoulder)
        q = np.array([-u[1], u[0]])
        c.stroke(move(m, [elbow - u * 2 - q * 11.5, elbow - u * 2 + q * 11.5]), 1.4, PIPING, alpha=0.8)
    else:
        # this sleeve is longer: it comes half way down his forearm, to the cuff of his glove
        cuff = elbow + (wrist - elbow) * 0.5
        sleeve = move(m, capsule(elbow, cuff, 12.6, 12.4))
        crisp(c, [sleeve], TUNIC, rim=0.6)
        c.over([move(m, oval(elbow[0], elbow[1], 9.5, 9.5))], TUNIC.base)       # no edge at the elbow, inside the sleeve
        band(c, m, cuff - p * 15 + d * 3, cuff + p * 15 + d * 3, 3.6, LEATHER, clip=[k.inset(move(m, capsule(elbow, wrist, 13.5, 12.0)), 0.5)],
             line=1.2)


def draw_hand(c, pose, side):
    """A fist in a black fingerless glove, his fingers showing. The sword hand's fingers are
    wrapped round the grip."""
    m = body(pose)
    if side < 0:
        _, elbow, hand = sword_arm(pose)
        along = math.radians(pose["sword"][2])
        g = np.array([math.cos(along), math.sin(along)])         # the way the grip runs
    else:
        elbow, hand = reach((SHOULDER_X, SHOULDER_Y), pose["off"], UPPER, FORE, pose["off_elbow"])
        g = np.array([-1.0, 0.0])
    d = unit(hand - elbow)
    if pose["rag"] and side > 0:
        # the cloth he polishes with, under his fist
        rag = move(m @ shift(*hand), spline([(-13, -2), (-4, -8), (10, -6), (15, 4), (9, 13), (-3, 10), (-12, 12)], n=5))
        c.paint([rag], T((240, 234, 220), shadow=(206, 196, 196), edge=(84, 70, 80)), line=2.0, form=0.2, cel=0.8, core=0,
                rim=0, weight=0.3, soft=0.3)
    fist = move(m, oval(hand[0] + d[0] * 1.5, hand[1] + d[1] * 1.5, HAND_R, HAND_R * 0.94))
    crisp(c, [fist], GLOVE, line=2.6, core=0, rim=1.0)
    # his fingers, on the far side of the fist from his wrist
    out = d - g * float(np.dot(d, g))
    out = unit(out) if float(np.hypot(*out)) > 0.2 else np.array([-g[1], g[0]])
    at = hand + d * 1.5 + out * 3.6
    fingers = move(m, capsule(at - g * 5.0, at + g * 5.0, 5.0, 5.0, n=8))
    c.paint([fingers], SKIN, line=1.7, form=0.2, cel=0.7, core=0, rim=0, weight=0.3, soft=0.3)
    for f in (-0.34, 0.34):
        c.stroke(move(m, [at + g * 10.0 * f - out * 3.2, at + g * 10.0 * f + out * 4.0]), 0.9, SKIN.edge, alpha=0.8)


def draw_trail(c, pose):
    """The smear a fast swing leaves: a crescent of light from where the blade was to where
    it is, widest and brightest at the blade and fading to nothing behind it. It is drawn on
    a sheet of its own (see `render_one`), so that it stays see-through."""
    trail = pose["trail"]
    if len(trail) < 2:
        return
    m = body(pose)
    lean = pose["sway"]
    n = len(trail)
    outer, inner, core = [], [], []
    for i, (x, y, a) in enumerate(trail):
        u = i / (n - 1)                                          # 0 at the oldest, 1 where the blade is now
        r = math.radians(a - lean)
        way = np.array([math.cos(r), math.sin(r)])
        base = reach((-SHOULDER_X, SHOULDER_Y), (x, y), UPPER, FORE, 1.0)[1]
        outer.append(base + way * (BLADE_TO - 3))
        inner.append(base + way * (BLADE_TO - 3 - 112 * u ** 1.5))
        core.append(base + way * (BLADE_TO - 3 - 26 * u ** 1.5))
    for i in range(n - 1):
        u = (i + 1) / (n - 1)
        c.over([move(m, np.array([outer[i], outer[i + 1], inner[i + 1], inner[i]]))], TRAIL, alpha=0.62 * u ** 1.2)
        c.over([move(m, np.array([outer[i], outer[i + 1], core[i + 1], core[i]]))], (255, 255, 255), alpha=0.9 * u ** 0.8)


def draw_sword(c, pose):
    """His sword: a broad straight blade with a darker groove and a hard shine, a black
    cross-guard trimmed with gold, a grip wrapped in leather and a dark pommel."""
    m = sword_m(pose)
    blade = soften([(BLADE_FROM, -14.5), (176, -14.5), (BLADE_TO, 0), (176, 14.5), (BLADE_FROM, 14.5)], [2, 7, 1.5, 7, 2], n=4)
    bl = move(m, blade)
    if pose["glow"] > 0:
        c.glow(bl, (160, 214, 255), 18 * pose["glow"], min(1.0, 0.7 * pose["glow"]))
    c.paint([bl], BLADE, line=2.8, form=0, cel=0, core=0, rim=0, weight=0.4)
    inner = [k.inset(bl, 2.8)]
    # the two bevels either side of the ridge: the one facing the light bright, the other dull
    normal = np.asarray(point(m, (0, -1))) - np.asarray(point(m, (0, 0)))
    upper_lit = float(np.dot(normal, k.LIGHT_DIR)) > 0
    lit = -1.0 if upper_lit else 1.0
    c.over([move(m, [(30, 0), (212, 0), (212, -lit * 18), (30, -lit * 18)])], BLADE.shadow, clip=inner)
    c.over([move(m, [(164, 0), (212, 0), (212, lit * 18), (164, lit * 18)])], BLADE.light, alpha=0.7, clip=inner)
    # the fuller, a broad darker groove down the middle, and the ridge running on to the point
    fuller = move(m, soften([(BLADE_FROM + 5, -5.2), (150, -4.6), (163, 0), (150, 4.6), (BLADE_FROM + 5, 5.2)],
                            [1.5, 3, 1, 3, 1.5], n=3))
    c.over([fuller], FULLER, clip=inner)
    c.stroke(move(m, [(BLADE_FROM + 6, lit * 4.8), (152, lit * 4.2)]), 1.0, BLADE.deep, alpha=0.9)
    c.stroke(move(m, [(BLADE_FROM + 6, -lit * 4.8), (152, -lit * 4.2)]), 0.9, BLADE.light, alpha=0.8)
    c.stroke(move(m, [(163, 0), (BLADE_TO - 6, 0)]), 1.0, BLADE.deep, alpha=0.8)
    # the hard shine: two bright bars slanting across the blade
    for x0, w, a in ((96, 15, 0.92), (119, 5, 0.8)):
        c.over([move(m, [(x0, -17), (x0 + w, -17), (x0 + w - 13, 17), (x0 - 13, 17)])], (255, 255, 255), alpha=a, clip=inner)
    c.stroke(move(m, [(BLADE_FROM + 4, lit * 10.8), (170, lit * 10.8)]), 1.3, (255, 255, 255), alpha=0.9)
    # the grip, wrapped in leather, and the pommel
    grip = move(m, soften([(-24, -5.4), (26, -5.4), (26, 5.4), (-24, 5.4)], 2, n=3))
    c.paint([grip], GRIP, line=2.2, form=0.2, cel=0.8, core=0, rim=0.5, soft=0.3)
    for x in range(-21, 22, 6):
        c.stroke(move(m, [(x, -4.6), (x + 4, 4.6)]), 1.1, GRIP.edge, alpha=0.75)
    pommel = move(m, spline([(-22, -6.5), (-28, -8.5), (-35, -6), (-37.5, 0), (-35, 6), (-28, 8.5), (-22, 6.5)], n=5))
    c.paint([pommel], GUARD, line=2.3, form=0.4, cel=0.8, core=0.3, rim=0.9, soft=0.3)
    c.over([move(m, oval(-31, lit * 3.0, 2.6, 1.6))], GUARD.rim, alpha=0.9)
    # the cross-guard: black, its ends flaring back towards his hand, with a gold collar at the blade
    guard = move(m, soften([(38, -8), (37, -27), (33, -37), (24, -41), (15, -37), (20, -27), (22, -9),
                            (22, 9), (20, 27), (15, 37), (24, 41), (33, 37), (37, 27), (38, 8)],
                           [3, 4, 5, 4, 3, 5, 3, 3, 5, 3, 4, 5, 4, 3], n=4))
    c.paint([guard], GUARD, line=2.5, form=0.4, cel=0.8, core=0.3, rim=1.1, soft=0.3)
    c.stroke(move(m, [(33.5, lit * 14), (32.5, lit * 26), (28, lit * 34)]), 1.5, GUARD.rim, alpha=0.9)
    collar = move(m, soften([(23, -11), (37, -11), (48, 0), (37, 11), (23, 11), (29, 0)], [2, 3, 2, 3, 2, 2], n=3))
    c.paint([collar], GOLD, line=1.9, form=0.35, cel=0.8, core=0, rim=0.6, weight=0.3, soft=0.3)
    c.over([move(m, oval(35, lit * 4.2, 3.8, 1.7))], GOLD.light, alpha=0.95)
    if pose["glow"] > 0.4:
        tip = point(m, (182, lit * 5))
        c.over([k.star(tip[0], tip[1], 17 * pose["glow"], 20)], (255, 255, 255), alpha=min(1.0, pose["glow"]))


def draw_grin(c, m, wide=1.0):
    """His wide grin, teeth together and showing, a little higher at one corner."""
    x, y = FACE.turned + 3.0, FACE.mouth_y
    w = 25.0 * wide
    shape = path([(x - w, y - 5.5), (x - w * 0.4, y - 3.0), (x + w * 0.3, y - 3.4), (x + w * 1.04, y - 8.5)],
                 [(x + w * 1.04, y - 8.5), (x + w * 0.84, y + 3.0), (x + w * 0.4, y + 10.5), (x, y + 12.5), (x - w * 0.5, y + 8.5),
                  (x - w * 0.86, y + 1.0), (x - w, y - 5.5)], n=6)
    teeth = T((255, 255, 255), shadow=(226, 222, 240), edge=k.mix(FACE.lash, FACE.mouth_in, 0.25))
    c.paint([move(m, shape)], teeth, line=2.1, form=0, cel=0, core=0, rim=0, weight=0.3)
    inside = [move(m, k.inset(shape, 2.1))]
    c.over([move(m, [(x - w, y + 6.5), (x + w, y + 5.0), (x + w, y + 16), (x - w, y + 16)])], teeth.shadow, alpha=0.8, clip=inside)
    # where his teeth meet, with a zigzag in the middle
    line = [(x - w * 0.86, y + 0.8), (x - w * 0.44, y + 3.2), (x - w * 0.2, y + 2.2), (x - w * 0.04, y + 5.0),
            (x + w * 0.14, y + 2.0), (x + w * 0.32, y + 4.4), (x + w * 0.5, y + 1.8), (x + w * 0.9, y - 1.6)]
    c.stroke(move(m, line), 1.0, (120, 96, 118), alpha=0.95)


def draw_brows(c, m, brows):
    """His brows, drawn over his hair. "cocky" is his own: one drawn down, the other raised;
    the rest ("soft", "frown", "up", "worried") are the kit's."""
    if brows != "cocky":
        k.draw_brows(c, m, FACE, brows)
        return
    y = FACE.brow_y
    left, right = -FACE.eye_x + FACE.turned, FACE.eye_x + FACE.turned
    c.taper(move(m, spline([(left - 15, y - 7), (left - 2, y - 2), (left + 12, y + 6)], closed=False, n=5)), 1.4, 3.6, FACE.brow)
    c.taper(move(m, spline([(right - 12, y + 3), (right, y - 5), (right + 14, y - 5)], closed=False, n=5)), 3.6, 1.4, FACE.brow)


def draw_head(c, pose):
    """His head: the inside of the hood, his face, his hair, then the hood round it, and the
    tufts of hair that flick out over the hood."""
    m = head(pose)
    opening = move(m, hood_opening())
    c.over([move(m, k.inset(hood_opening(), -5.0))], HOOD_IN.base)
    c.over([move(m, oval(8, 70, 80, 40))], HOOD_IN.shadow, clip=[opening])
    face = move(m, head_shape())
    c.paint([face], SKIN, form=0.16, cel=0.5, core=0, rim=0.8, weight=0.5)
    c.darken([move(m, hair_shape() + (4, 9))], ON_SKIN, alpha=0.9, blur=1.4, clip=[face])   # his hair's shadow on his brow
    k.draw_blush(c, m, FACE, pose["blush"], lines=True)
    eyes = pose["eyes"]
    for side, state in ((-1, eyes[0]), (1, eyes[1])):
        k.draw_eye(c, m, FACE, side, state, pose["look"])
    k.draw_nose(c, m, FACE)
    if pose["mouth"] == "grin":
        draw_grin(c, m, pose["open"])
    else:
        k.draw_mouth(c, m, FACE, pose["mouth"], pose["open"])
    # his hair
    hair = [move(m, hair_shape())]
    crisp(c, hair, HAIR, form=0.4, cel=0.8, core=0.35, rim=1.0)
    hx, hy = pose["hair"]
    inside = [k.inset(hair[0], 2.6)]
    for a, b, tip, belly in LOCKS:
        strand = move(m, lock(a, b, (tip[0] + hx * 0.25, tip[1] + hy * 0.2), belly))
        c.paint([strand], HAIR, line=2.0, form=0.35, cel=0.9, core=0, rim=0.35, weight=0.4, soft=0.3)
        c.over([move(m, ribbon([a, b], 9.0))], HAIR.base)                                    # no edge where it grows from
    for x0, y0, x1, y1 in ((-58, -6, -64, -30), (40, -22, 30, -54), (66, 0, 72, -22)):                    # strands, dark
        c.taper(move(m, spline([(x0, y0), ((x0 + x1) / 2 + 3, (y0 + y1) / 2), (x1, y1)], closed=False, n=5)), 2.0, 0.4,
                HAIR.deep, alpha=0.9, clip=inside)
    # the shine: pale blue dashes and dots high on each side
    for x0, y0, x1, y1, w in ((-56, -42, -36, -60, 7.5), (38, -64, 62, -46, 7.5), (-22, -72, -14, -74, 5.0)):
        c.over([move(m, capsule((x0, y0), (x1, y1), w / 2, w / 2 * 0.7, n=8))], SHINE, alpha=0.95, clip=inside)
    for x, y, r in ((-28, -65, 2.6), (68, -37, 2.8), (30, -70, 2.4)):
        c.over([move(m, oval(x, y, r, r, n=12))], SHINE, alpha=0.95, clip=inside)
    # the hood's shadow on his hair and face, then the hood itself
    wide, cast = k.inset(hood_opening(), -30.0), hood_opening() + (5.0, 9.0)
    c.darken([move(m, np.vstack([wide, wide[:1], cast[:1], cast[::-1]]))], (150, 130, 190), alpha=0.75, blur=1.6,
             clip=[opening])
    hood = move(m, hood_ring(pose))
    crisp(c, [hood], HOOD, form=0.4, cel_offset=13.0, core=0.4, rim=0)
    draw_hood_folds(c, pose, m, [hood])
    # the tufts over the hood's edge
    tufts = [move(m, lock(a, b, (tip[0] + hx, tip[1] + hy), 3.0 if tip[0] < 0 else -3.0)) for a, b, tip in TUFTS]
    crisp(c, tufts, HAIR, line=2.4, form=0.3, cel=0.7, core=0, rim=0.8, weight=0.4)
    for a, b, tip in TUFTS:
        c.over([move(m, ribbon([a, b], 8.0))], HAIR.base)
    draw_brows(c, m, pose["brows"])


def draw_hood_folds(c, pose, m, outside):
    """The hood's creases, the seam over its top and the light on its crown."""
    ox, oy = pose["hoodtip"]
    c.soft([move(m, ribbon(spline([(-78, -74), (-44, -100), (-4, -108)], closed=False, n=8), [2, 9, 2]))], HOOD.light,
           alpha=0.85, blur=1.6, clip=outside)
    c.soft([move(m, ribbon(spline([(-100, -30), (-104, -6), (-98, 22)], closed=False, n=8), [2, 6, 2]))], HOOD.light,
           alpha=0.6, blur=1.6, clip=outside)
    # a rim of light just inside the hood's edge, down the front of it (the outline's second run
    # is the top and front: eight points to each of its stretches, after the seven up the back)
    edge = k.inset(hood_outline(pose), 4.6)[(7 + 6) * 8 + 2:(7 + 8) * 8 + 2]
    c.taper(move(m, edge), 0.6, 0.6, HOOD.rim, mid=2.2, alpha=0.9, clip=outside)
    for pts, w in (([(-124 + ox * 0.8, -70 + oy * 0.8), (-100, -66), (-82, -56)], 1.8),         # from the point
                   ([(-92, 40), (-84, 62), (-66, 80)], 1.8), ([(-50, 86), (-36, 96), (-18, 101)], 1.5),
                   ([(60, -92), (76, -62), (84, -30)], 1.4)):
        c.taper(move(m, spline(pts, closed=False, n=6)), 0.5, 0.5, HOOD.deep, mid=w, alpha=0.85, clip=outside)


def draw_back_of_head(c, pose):
    """Seen from behind, partway through a turn: all hood, its point hanging down the back."""
    m = head(pose)
    ox, oy = pose["hoodtip"]
    hood = move(m, spline([(0, -120), (56, -108), (88, -62), (94, -6), (84, 52), (54, 96), (0, 110), (-54, 96), (-84, 52),
                           (-94, -6), (-88, -62), (-56, -108)], n=8))
    crisp(c, [hood], HOOD, form=0.4, core=0.4, rim=1.2)
    tip = move(m, lock((-24, -58), (24, -58), (5 + ox * 1.5, 2 + oy), 0.0))
    crisp(c, [tip], HOOD, line=2.6, form=0.3, cel=0.9, core=0.3, rim=0.8)
    c.over([move(m, ribbon([(-22, -59), (22, -59)], 8.0))], HOOD.base)
    c.darken([move(m, lock((-24, -52), (24, -52), (9 + ox * 1.5, 12 + oy), 0.0))], (190, 150, 180), alpha=0.5, blur=2.0, clip=[hood])
    crisp(c, [tip], HOOD, line=2.6, form=0.3, cel=0.9, core=0.3, rim=0.8)
    c.over([move(m, ribbon([(-22, -59), (22, -59)], 8.0))], HOOD.base)
    for pts in ([(-60, -40), (-70, 10), (-56, 62)], [(58, -50), (70, 0), (60, 58)], [(0, -116), (2, -84), (0, -62)]):
        c.taper(move(m, spline(pts, closed=False, n=6)), 0.5, 0.5, HOOD.deep, mid=2.0, alpha=0.85)
    c.soft([move(m, ribbon(spline([(-70, -70), (-40, -98), (0, -108)], closed=False, n=8), [2, 9, 2]))], HOOD.light,
           alpha=0.85, blur=1.6, clip=[hood])


def draw_sword_arm(c, pose):
    """The sword arm, the sword in its hand and the plate on its shoulder (when the sword is
    not drawn behind him)."""
    draw_arm(c, pose, -1)
    if pose["layer"] != "back" or pose["spin"]:
        draw_sword(c, pose)
    draw_hand(c, pose, -1)


def render_one(pose):
    c = k.Canvas()
    away = facing_away(pose)
    k.draw_fx(c, pose["fx_back"])
    layer = pose["layer"]
    if pose["spin"]:
        # turning, the sword is behind him for the half of the turn it is on his far side
        layer = "front" if math.sin(math.radians(pose["spin"])) > 0 else "behind"
    if layer == "behind":
        draw_sword_arm(c, pose)
    if not away:
        draw_cape(c, pose)
    if layer == "back":
        draw_sword(c, pose)
    draw_legs(c, pose)
    draw_torso(c, pose)
    if not pose["off_over"]:
        draw_arm(c, pose, 1)
        draw_hand(c, pose, 1)
    if layer in ("mid", "back"):
        draw_sword_arm(c, pose)
    if away:
        draw_cape(c, pose, back=True)
        draw_back_of_head(c, pose)
    else:
        draw_head(c, pose)
        draw_cowl(c, pose)
        draw_pauldron(c, pose, 1)
    if layer == "front":
        draw_sword_arm(c, pose)
    if pose["off_over"]:
        draw_arm(c, pose, 1)
        draw_hand(c, pose, 1)
    if not away:
        draw_pauldron(c, pose, -1)
    k.draw_fx(c, pose["fx"])
    picture = c.finish()
    if len(pose["trail"]) > 1:
        # the smear of a swing goes over the finished drawing: it has no edge, and what is under it shows through
        light = k.Canvas()
        draw_trail(light, pose)
        picture = Image.fromarray(picture, "RGBA")
        picture.alpha_composite(Image.fromarray(light.finish(outline=0), "RGBA"))
        picture = np.asarray(picture)
    return picture


def render(pose):
    """The pose, drawn (several moments of a fast turn averaged, for its blur)."""
    pose = {**DEFAULT, **pose}
    if pose["smear"] <= 0:
        return render_one(pose)
    n = 5
    acc = None
    for i in range(n):
        sub = {**pose, "spin": pose["spin"] - pose["smear"] * i / (n - 1)}
        im = render_one(sub).astype(np.float32)
        a = im[..., 3:4] / 255.0
        pre = np.concatenate([im[..., :3] * a, a], axis=2)
        acc = pre if acc is None else acc + pre
    acc /= n
    alpha = acc[..., 3:4]
    rgb = np.where(alpha > 1e-4, acc[..., :3] / np.maximum(alpha, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)], axis=2).astype(np.uint8)


# ---------------------------------------------------------------- movement

SPRINGS = [
    # key, what it hangs from, how fast it swings back (per second), how soon it settles,
    # how hard his movement throws it about, and how far it may go (units)
    ("cape", lambda p: point(body(p, flat=False), (0.0, -40.0)), 1.7, 0.3, 2.4, 64.0),
    ("hoodtip", lambda p: point(head(p), HOOD_TIP), 3.0, 0.26, 0.36, 20.0),
    ("hair", lambda p: point(head(p), (96.0, -20.0)), 3.8, 0.24, 0.4, 12.0),
    ("pouch", lambda p: point(body(p, flat=False), (-22.0, -92.0)), 2.6, 0.3, 0.5, 9.0),
]

BEAT = 0.5
RAISED = (-90.0, -216.0, -100.0)        # the sword thrust up as high as it goes
SALUTE = (-4.0, -134.0, -90.0)          # upright before his face
LAP = (-57.0, -79.0, -13.0)            # sitting: slanted across his lap
POINT = (-20.0, -129.0, -8.0)           # levelled ahead of him


def track(t, keys):
    """A value that passes through `keys`, a list of (time, value) or (time, value, how it
    gets there): "smooth" (the default: easing out of the last key and into this one), "in"
    (gathering speed, for a swing that lands hard), "out" (losing it, for a settle) or "lin".
    A value is a number or several."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0, *_), (t1, v1, *how) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-9)
            kind = how[0] if how else "smooth"
            u = smooth(u) if kind == "smooth" else u * u if kind == "in" else 1 - (1 - u) ** 2 if kind == "out" else u
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * u for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def blend(a, b, u):
    u = smooth(u)
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def swing_trail(sword_at, t, loop, span=0.07, least=28.0, n=25):
    """Where the sword has been over the last `span` seconds, oldest first, if it has turned
    at least `least` degrees in them: the smear of a fast swing. Otherwise nothing."""
    states = [sword_at((t - span * (1 - i / (n - 1))) % loop) for i in range(n)]
    if abs(states[-1][2] - states[0][2]) < least:
        return ()
    return tuple(tuple(round(v, 2) for v in state) for state in states)


def full(pose):
    return {**DEFAULT, **pose}


def idle_sword(t):
    return track(t, [(0.0, REST_SWORD), (2.8, REST_SWORD), (3.0, (-100.0, -194.0, -131.0)),
                     (3.2, (-18.0, -128.0, 0.0), "in"), (3.4, POINT, "out"), (3.9, POINT), (4.05, (-22.0, -126.0, -2.0)),
                     (4.3, (-99.0, -198.0, -123.0)), (4.5, REST_SWORD, "out"), (6.0, REST_SWORD)])


def idle(t):
    """Stands as in the reference, sword held high and a fist on his hip: breathes, blinks and
    glances aside. Now and then he swings the sword down to level it ahead of him, a glint
    running along the blade, and swings it back up with a wink."""
    eyes = blink(t, 0.9) or blink(t, 5.3) or OPEN
    glance = bump(t, 1.3, 0.25, 0.7, 0.3)
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0)
    out = bump(t, 3.0, 0.22, 0.75, 0.35)                    # how far into the flourish he is
    pose = dict(eyes=eyes, look=(0.7 * glance, 0.0), tilt=3 * glance - 2 * out, nod=1.4 * breath,
                sway=-1.2 + 1.2 * math.cos(2 * math.pi * t / 6.0) + 2.0 * out, squash=0.011 * breath,
                sword=idle_sword(t), elbow=track(t, [(0, -1.0), (3.0, -1.0), (3.2, 1.0), (4.05, 1.0), (4.3, -1.0)]),
                trail=swing_trail(idle_sword, t, 6.0, span=0.1), crouch=0.12 * out)
    if 2.85 <= t < 4.1:
        pose.update(eyes=NARROW, brows="frown", look=(0.5, 0.0))
    if 3.4 <= t < 3.95:
        u = (t - 3.4) / 0.55                                 # the glint runs along the blade
        at = sword_point(full(pose), 50 + 140 * u, -6)
        pose["fx"] = (("spark", round(at[0], 1), round(at[1], 1), round(17 * math.sin(math.pi * u) ** 0.6, 1), 20,
                       (255, 255, 255), 1.0),)
        pose["glow"] = 0.5 * math.sin(math.pi * u)
    if 4.3 <= t < 4.9:
        pose.update(eyes=("open", "wink"), brows="soft")
    return pose


def walk(t):
    """One stride, marching: the sword held up and bobbing, his free arm swinging, his cape
    streaming behind."""
    a = 2 * math.pi * t / 0.5
    swing = 24 * math.sin(a)
    step = abs(math.sin(a))
    return dict(legs=((swing, 11 * max(0.0, -math.cos(a))), (-swing, 11 * max(0.0, math.cos(a)))), feet="ahead",
                crouch=0.16 - 0.14 * step, lean=3.5, sway=1.6 * math.sin(a), tilt=-1.5 * math.sin(a),
                sword=(-92.0, -197.0 + 4 * step, -119.0 + 4 * math.sin(a - 0.6)),
                off=(40 + 13 * math.sin(a), -100.0 + 4 * math.cos(a)), cape=(-20.0, -3.0), hoodtip=(-3.0, 1.0),
                hair=(-2.0, 0.0))


def polish_sword(t):
    return track(t, [(0.0, LAP), (3.75, LAP), (3.95, (-54.0, -100.0, -27.0)), (4.45, (-54.0, -99.0, -26.0)), (4.8, LAP),
                     (5.0, LAP)])


def on_blade(sword, along, across=-2.0):
    """A point on the blade of a sword held at `sword`, in body units (for a hand laid on it)."""
    x, y, a = sword
    c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (x + along * c - across * s_, y + along * s_ + across * c)


def sitting(t):
    """Sat cross-legged on his cape with the sword across his lap. Now and then he polishes the
    blade with a cloth, then lifts it to see it shine."""
    eyes = blink(t, 0.7) or blink(t, 4.6) or OPEN
    polish = bump(t, 1.5, 0.25, 1.8, 0.25)
    rub = math.sin(2 * math.pi * (t - 1.5) / 0.5) if 1.5 <= t < 3.8 else 0.0
    admire = bump(t, 3.8, 0.2, 0.5, 0.3)
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 2.5)
    sword = polish_sword(t)
    pose = dict(seated=True, sword=sword, elbow=1.0, squash=0.01 * breath,
                off=blend((62.0, -84.0), on_blade(sword, 98 + 26 * rub), polish), off_over=True, rag=polish > 0.3,
                eyes=eyes, tilt=-2 + 2 * math.sin(2 * math.pi * t / 5.0) + 3 * polish, nod=5 * polish - 2 * admire,
                look=(0.3 * polish - 0.5 * admire, 0.7 * polish - 0.3 * admire), sway=1.5 * rub * polish)
    if polish > 0.5:
        pose.update(mouth="cat", eyes=HAPPY if 2.0 <= t < 3.0 else eyes)
    if 3.9 <= t < 4.5:
        tip = sword_point(full(pose), 176, -6)
        pose["fx"] = (("spark", round(tip[0], 1), round(tip[1], 1), round(19 * math.sin(math.pi * (t - 3.9) / 0.6), 1), 20,
                       (255, 255, 255), 1.0),)
        pose["glow"] = 0.6 * math.sin(math.pi * (t - 3.9) / 0.6)
    return pose


def asleep(t):
    """Dozing where he sits, the sword across his lap, his head sunk in his hood and nodding as
    he breathes, a bubble growing and shrinking at his nose. The app adds the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    size = 3 + 10.5 * breath ** 1.2
    pose = dict(seated=True, sword=LAP, elbow=1.0, off=on_blade(LAP, 96), off_over=True, eyes=CLOSED, brows="soft", mouth="o",
                open=0.6, nod=13.0 - 3.5 * breath, tilt=-9.0 + 1.5 * breath, sway=-2.0, blush=1.0, squash=0.014 * (1 - breath),
                hoodtip=(2.0, 5.0))
    at = point(head(full(pose)), (12 + size * 0.9, 46 + size * 0.3))
    pose["fx"] = (("bubble", round(at[0], 1), round(at[1], 1), round(size, 1), 1.0),)
    return pose


def carried(t):
    """Picked up: eyes wide, legs kicking, sword and free arm waving, his cape swinging under him."""
    u = 2 * math.pi * t / 0.4
    return dict(eyes=WIDE, mouth="o", brows="up", lean=3 * math.sin(u), sway=4 * math.sin(u + 1.0), tilt=-3 * math.sin(u + 0.5),
                legs=((24 * math.sin(u), 7 + 4 * math.sin(u)), (-24 * math.sin(u), 7 - 4 * math.sin(u))),
                sword=(-88.0, -190.0, -128 + 16 * math.sin(u + 0.8)), off=(70.0, -172.0 + 9 * math.sin(u)), off_elbow=1.0,
                cape=(0.0, 4.0))


def falling(t):
    """Dropped: mouth open, sword and arm thrown up, his cape and the point of his hood
    streaming above him."""
    u = 2 * math.pi * t / 0.24
    return dict(eyes=WIDE, mouth="open", brows="up", legs=((16 + 7 * math.sin(u), 12), (-14 + 7 * math.sin(u + 2), 14)),
                sword=(-86.0, -214.0, -104 + 5 * math.sin(u)), off=(72.0, -184.0 + 4 * math.sin(u + 1)), off_elbow=1.0,
                cape=(6 * math.sin(u), -72.0), flare=0.7 + 0.06 * math.sin(u + 1), hoodtip=(2.0, -16.0 + 2 * math.sin(u)),
                hair=(0.0, -8.0), pouch=(0.0, -6.0), tilt=2 * math.sin(u))


WIND_UP = (-106.0, -188.0, -154.0)      # drawn back over his shoulder, before the cut
CUT = (36.0, -113.0, 18.0)              # where the cut ends: across him, low and ahead


def swing_sword(t):
    x, y, a = track(t, [(0.0, RAISED), (0.22, (-92.0, -210.0, -106.0), "out"), (0.4, WIND_UP),
                        (0.5, (40.0, -110.0, 24.0), "in"), (0.58, CUT, "out"), (0.7, CUT),
                        (0.79, (40.0, -106.0, 27.0)), (0.94, (-88.0, -220.0, -96.0), "in"), (1.0, RAISED, "out")])
    if 0.5 <= t < 0.8:
        # the blade shivers as the cut stops
        a += 7 * math.exp(-9 * (t - 0.5)) * math.cos(2 * math.pi * (t - 0.5) / 0.15) * (1 - ease(t, 0.7, 0.8))
    return x, y, a


def sword_swing(t):
    """Sword Swing: on the first beat the sword is thrust up with a shout and a hop; he draws
    it back over his shoulder, and on the second beat cuts down across himself, leaving a
    trail of light, his cape and hood swinging after; then an upward cut brings it back."""
    hop = math.sin(math.pi * ((t + 0.05) % 1.0) / 0.23) if (t + 0.05) % 1.0 < 0.23 else 0.0
    land = bump(t, 0.18, 0.04, 0.0, 0.1)
    cut = track(t, [(0.0, 0.0), (0.4, 0.0), (0.5, 1.0, "in"), (0.79, 1.0), (0.94, 0.0)])    # 1 while the sword is down
    dip = bump(t, 0.68, 0.1, 0.0, 0.1)                                                        # gathering himself for the upward cut
    back = bump(t, 0.24, 0.14, 0.02, 0.07)                                                    # drawn back, before the cut
    pose = dict(sword=swing_sword(t), elbow=1 - 2 * (1 - cut), trail=swing_trail(swing_sword, t, 1.0, span=0.06),
                off=track(t, [(0.0, (64.0, -176.0)), (0.22, (62.0, -170.0)), (0.4, (48.0, -146.0)), (0.5, (66.0, -122.0), "in"),
                              (0.79, (62.0, -116.0)), (0.94, (64.0, -180.0), "in"), (1.0, (64.0, -176.0))]),
                off_elbow=track(t, [(0.0, 1.0), (0.3, 1.0), (0.5, -1.0), (0.79, -1.0), (0.94, 1.0)]),
                dy=-13 * hop, squash=0.05 * land - 0.03 * hop,
                crouch=0.2 * back + 0.42 * cut + 0.14 * dip - 0.1 * math.exp(-9 * max(t - 0.5, 0)) * math.sin(
                    2 * math.pi * max(t - 0.5, 0) / 0.2) * (t < 0.8),
                lean=-5 * back + 7 * cut, dx=-4 * back + 8 * cut, sway=-3 * back + 4 * cut, tilt=-4 * back + 5 * cut - 2 * hop,
                legs=((7 * cut + 3 * back, 0.0), (-7 * cut - 3 * back, 0.0)))
    if t < 0.24 or t >= 0.94:
        pose.update(eyes=HAPPY, mouth="shout")
    elif t < 0.42:
        pose.update(eyes=NARROW, brows="frown", look=(0.6, 0.2))
    elif t < 0.66:
        pose.update(brows="frown", mouth="shout", look=(0.5, 0.4))
    else:
        pose.update(eyes=NARROW if t < 0.8 else OPEN, brows="frown", look=(0.5, 0.2))
    if 0.48 <= t < 0.7:
        # the cut lands: a flash off the point of the blade
        at = sword_point(full(pose), 196)
        pose["fx"] = burst(t, 0.48, 0.22, at, 46, count=5, size=13, colours=((255, 255, 255), (200, 228, 255)))
    return pose


def ring(turn_deg, sweep=130, rx=276.0, ry=44.0, y=-150.0, alpha=0.85):
    """The ring of wind the blade's point leaves as he turns: an arc trailing from where the
    point is, split into the part in front of him and the part behind."""
    front, back = [], []
    at = 180.0 - turn_deg                       # the point starts out on the left of the picture
    for part in range(6):
        a0 = at + sweep * part / 6
        a1 = at + sweep * (part + 1) / 6
        pts = [(rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)]
        mid = math.sin(math.radians((a0 + a1) / 2))
        fade = alpha * (1 - part / 6)
        for width, colour, a in ((22.0, WIND, 0.7), (7.0, (255, 255, 255), 1.0)):
            (back if mid < 0 else front).append(("streak", pts, width * (1 - part / 7), colour, round(fade * a, 2)))
    return tuple(front), tuple(back)


COILED = (-66.0, -124.0, 172.0)         # drawn back at his side, as the Whirlwind starts
WOUND = (-80.0, -122.0, 166.0)          # and further back still, the moment before he turns
SWEEP = (-78.0, -148.0, 180.0)          # held out level, for the turns


def whirlwind(t):
    """Whirlwind: he crouches with the sword drawn back while the wind gathers, spins round
    twice with the blade held out, his cape thrown wide, leaving a ring of wind, and comes
    out of it facing us with the sword thrust high in a burst of sparks."""
    if t < 0.5:
        u = t / 0.5
        gather = []
        for i in range(5):
            a = 2 * math.pi * (i / 5 + u * 0.6)
            r = 150 * (1 - u) + 44
            gather.append(("streak", [(r * math.cos(a + d), -110 + 0.4 * r * math.sin(a + d)) for d in np.linspace(0, 1.1, 8)],
                           13, WIND, round(min(1.0, 2.2 * u) * (1 - smooth((u - 0.75) / 0.25)), 2)))
        shake = 1.3 * u * math.sin(2 * math.pi * t / 0.1)        # he trembles as it builds
        return dict(crouch=0.6 * smooth(u * 1.4), sword=blend(COILED, WOUND, u), elbow=1.0, layer="back",
                    off=blend((-6.0, -132.0), (-16.0, -126.0), u), lean=-3 * smooth(u), sway=-5 * smooth(u), dx=shake,
                    tilt=4 * smooth(u), eyes=NARROW, brows="frown", mouth="firm", look=(0.5, 0.0), glow=0.9 * u,
                    fx=tuple(gather), flare=0.3 * u, cape=(0.0, -10.0 * u), hoodtip=(0.0, -4.0 * u),
                    squash=0.03 * smooth(u * 1.4))
    if t < 1.4:
        u = (t - 0.5) / 0.9
        turns = 720 * (u - math.sin(2 * math.pi * u) / (2 * math.pi))
        speed = 720 * (1 - math.cos(2 * math.pi * u)) / 0.9          # degrees a second
        front, back = ring(turns, alpha=0.85 * min(1.0, speed / 500))
        puffs = tuple(("puff", round(x, 1), -4.0, 12.0, round(0.5 * math.sin(math.pi * u), 2)) for x in (-64, 64))
        go = smooth(u * 5)
        return dict(spin=turns, smear=min(speed / 20 * 0.8, 70), crouch=0.6 - 0.3 * go, dy=-16 * math.sin(math.pi * u),
                    sword=blend(WOUND, SWEEP, u * 6), elbow=1.0, off=blend((-16.0, -126.0), (64.0, -150.0), u * 6),
                    off_elbow=-1 + 2 * smooth(u * 6), eyes=NARROW, brows="frown", mouth="shout", glow=0.9, fx=front + puffs,
                    fx_back=back, flare=0.3 + 0.7 * min(1.0, speed / 700), cape=(0.0, -10.0 * (1 - go)),
                    squash=0.03 * (1 - go), sway=-5 * (1 - go), lean=-3 * (1 - go))
    u = (t - 1.4) / 0.6
    tip = sword_point(full(dict(sword=RAISED)), 200)
    # (angles the short way round: from pointing left, up past his shoulder)
    pose = dict(sword=track(u, [(0.0, SWEEP), (0.22, (-88.0, -222.0, 264.0), "out"), (0.4, RAISED[:2] + (260.0,))]), elbow=-1.0,
                off=blend((64.0, -150.0), (64.0, -176.0), u / 0.2), off_elbow=1.0, eyes=HAPPY, mouth="shout",
                glow=1.2 * (1 - smooth(u)), crouch=0.3 * (1 - smooth(u / 0.2)), flare=0.3 * (1 - smooth(u / 0.3)),
                dy=-14 * math.sin(math.pi * min(u / 0.45, 1.0)), squash=0.05 * bump(u, 0.42, 0.06, 0.0, 0.16),
                fx=burst(t, 1.45, 0.45, tip, 104, count=10, size=18, colours=((255, 255, 255), (190, 226, 255), (255, 230, 150))))
    if u > 0.62:
        # into the crouch the clip starts with, so it loops
        back_u = (u - 0.62) / 0.38
        pose.update(sword=blend(RAISED, COILED[:2] + (COILED[2] - 360.0,), back_u), elbow=-1 + 2 * smooth(back_u),
                    layer="back" if back_u > 0.6 else "front",
                    off=blend((64.0, -176.0), (-6.0, -132.0), back_u), off_elbow=1 - 2 * smooth(back_u), mouth="grin",
                    eyes=NARROW if back_u > 0.5 else HAPPY, brows="frown" if back_u > 0.5 else "cocky")
    return pose


BOW = (-86.0, -116.0, -208.0)           # the sword swept down and out to his side, for the bow


def salute_sword(t):
    return track(t, [(0.0, REST_SWORD), (0.08, (-98.0, -200.0, -119.0)), (0.3, (-2.0, -137.0, -88.0), "in"),
                     (0.4, SALUTE, "out"), (1.0, SALUTE), (1.08, (-2.0, -138.0, -86.0)), (1.34, (-88.0, -114.0, -215.0), "in"),
                     (1.45, BOW, "out"), (1.52, BOW), (1.78, (-98.0, -202.0, -110.0)), (1.88, REST_SWORD, "out"),
                     (2.0, REST_SWORD)])


def knights_salute(t):
    """Knight's Salute: the sword brought upright before his face, a glint running up the
    blade; then swept down and out to his side as he bows with his hand on his heart; and
    back up high with a grin and a wink."""
    bow = bump(t, 1.08, 0.3, 0.14, 0.3)
    heart = bump(t, 1.0, 0.3, 0.3, 0.26)
    pose = dict(sword=salute_sword(t), trail=swing_trail(salute_sword, t, 2.0, span=0.06),
                elbow=track(t, [(0.0, -1.0), (0.1, -1.0), (0.32, 1.0), (1.1, 1.0), (1.36, -1.0)]),
                off=blend(REST_OFF, (-2.0, -136.0), heart), nod=13 * bow, tilt=-5 * bow, crouch=0.3 * bow, lean=2.5 * bow,
                squash=0.02 * bump(t, 0.3, 0.05, 0.0, 0.12))
    if t < 0.36:
        pose.update(eyes=NARROW, mouth="firm", brows="frown")
    elif t < 1.0:
        pose.update(eyes=CLOSED if t > 0.44 else NARROW, mouth="firm", brows="soft")
        if 0.5 <= t < 0.95:
            u = (t - 0.5) / 0.45                             # the glint runs up the blade
            at = sword_point(full(pose), 46 + 150 * u, -7)
            pose["fx"] = (("spark", round(at[0], 1), round(at[1], 1), round(18 * math.sin(math.pi * u) ** 0.6, 1), 20,
                           (255, 255, 255), 1.0),)
            pose["glow"] = 0.8 * math.sin(math.pi * u)
    elif t < 1.56:
        pose.update(eyes=CLOSED, mouth="smile", brows="soft")
    else:
        pose.update(eyes=("open", "wink") if t < 1.92 else OPEN, brows="soft" if t < 1.92 else "cocky",
                    fx=burst(t, 1.8, 0.2, sword_point(full(dict()), 196), 52, count=6, size=14,
                             colours=((255, 255, 255), (255, 230, 150))))
    return pose


CLIPS = {
    "idle": ("idle", None, idle, 6.0, 10),
    "walk": ("walk", None, walk, 0.5, 20),
    "sit": ("sit", None, sitting, 5.0, 10),
    "sleep": ("sleep", None, asleep, 4.0, 10),
    "dance": ("dance", "Sword Swing", sword_swing, 1.0, 20),
    "dance_whirlwind": ("dance_whirlwind", "Whirlwind", whirlwind, 2.0, 20),
    "dance_knights_salute": ("dance_knights_salute", "Knight's Salute", knights_salute, 2.0, 20),
    "drag": ("drag", None, carried, 0.4, 20),
    "fall": ("fall", None, falling, 0.24, 25),
}


def main():
    k.make_pack(PACK, HERE, "Rowan", 162, CLIPS, render, DEFAULT, SPRINGS)


# ---------------------------------------------------------------- pictures

def preview(poses, name="preview.png"):
    images = [Image.fromarray(render(p), "RGBA") for p in poses]
    w, h = images[0].size
    board = Image.new("RGBA", (w * len(images), h), (52, 56, 84, 255))
    for i, im in enumerate(images):
        board.alpha_composite(im, (i * w, 0))
    board.save(HERE / name)


# the picture in the README: its label, the clip, and the moment of it shown (seconds)
SHOWCASE = (("Idle", "idle", 0.0), ("Walking", "walk", 0.15), ("Sword Swing", "dance", 0.45),
            ("Whirlwind", "dance_whirlwind", 0.7), ("Knight's Salute", "dance_knights_salute", 0.7), ("Napping", "sleep", 2.0))
NEON = ((255, 95, 210), (60, 242, 255), (255, 228, 92), (140, 255, 122), (255, 138, 92), (182, 156, 255))   # the app's dance lights
SHOWCASE_FONTS = ("/usr/share/fonts/opentype/inter/Inter-Regular.otf", "Inter-Regular.otf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf", "Arial.ttf")


def showcase(path, size=(1880, 700), tall=300.0):
    """Draws docs/rowan.png, the picture of him in the README: one frame of each of six clips,
    read back from the sheets in the pack, on a floor, each with its name. It is laid out the
    way the app's tools/showcase.gd lays the same picture out (a shadow under his feet, the
    pool of coloured light the app puts under a dance), so it can be drawn without the app."""
    manifest = json.loads((PACK / "character.json").read_text())

    def frame(key, seconds):
        clip = manifest["clips"][key]
        sheet = Image.open(PACK / clip["file"]).convert("RGBA")
        w, h = sheet.width // clip["columns"], sheet.height // clip["rows"]
        at, i = 0.0, 0
        for i, ms in enumerate(clip["durations"]):
            at += ms / 1000.0
            if at > seconds + 1e-6:
                break
        return sheet.crop(((i % clip["columns"]) * w, (i // clip["columns"]) * h, (i % clip["columns"] + 1) * w,
                           (i // clip["columns"] + 1) * h)), clip["anchor"]

    idle, _ = frame("idle", 0.0)
    scale = tall / (idle.height - 4)                          # the app shows the idle clip `tall` pixels high
    box = idle.getbbox()
    reach = (0.2 + 0.2 * min(max((box[2] - box[0]) / (box[3] - box[1]), 0.3), 2.5)) * tall
    width, height = size
    ss = 3
    page = Image.new("RGBA", (width * ss, height * ss))
    top, bottom = np.array((31, 33, 66)), np.array((44, 43, 94))
    shade = np.linspace(0.0, 1.0, height * ss)[:, None, None]
    page.paste(Image.fromarray((top + (bottom - top) * shade).repeat(width * ss, axis=1).astype(np.uint8), "RGB"))
    step = width / len(SHOWCASE)
    placed = []
    for i, (label, key, seconds) in enumerate(SHOWCASE):
        feet = (step * (i + 0.5), height - 90.0)
        floor = Image.new("RGBA", page.size)
        pen = ImageDraw.Draw(floor)

        def ellipse(rx, ry, colour, alpha):
            pen.ellipse(((feet[0] - rx) * ss, (feet[1] - ry) * ss, (feet[0] + rx) * ss, (feet[1] + ry) * ss),
                        fill=tuple(colour) + (round(255 * alpha),))
            page.alpha_composite(floor)
            pen.rectangle((0, 0) + floor.size, fill=(0, 0, 0, 0))
        if key.startswith("dance"):
            beat = seconds * 2.0
            colour, hit = NEON[int(beat) % len(NEON)], math.exp(-(beat % 1.0) * 3.5)
            ellipse(reach * (1.5 + 0.25 * hit), reach * 0.2 * (1.5 + 0.25 * hit), colour, 0.10 + 0.14 * hit)
            ellipse(reach * 1.1, reach * 0.22, colour, 0.16 + 0.22 * hit)
        ellipse(reach, reach * 0.2, (0, 0, 0), 0.24)
        image, anchor = frame(key, seconds)
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
        placed.append((image, (round(feet[0] - anchor[0] * scale), round(feet[1] - anchor[1] * scale)), label, step * i + 20))
    page = page.resize(size, Image.LANCZOS)
    font = None
    for name in SHOWCASE_FONTS:
        try:
            font = ImageFont.truetype(name, 22)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default(22)
    for image, at, label, x in placed:
        page.alpha_composite(image, at)
        ImageDraw.Draw(page).text((x, height - 24), label, font=font, fill=(255, 255, 255, 235), anchor="ls")
    page.convert("RGB").save(path, optimize=True)
    print(f"{path}: {page.width}x{page.height}")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview([{}, sword_swing(0.0), sword_swing(0.5), knights_salute(0.6), sitting(2.2), whirlwind(0.72), falling(0.1)])
    elif "--showcase" in sys.argv:
        showcase(PACK.parent.parent / "docs" / "rowan.png")
    else:
        main()
