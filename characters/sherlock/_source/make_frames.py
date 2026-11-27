#!/usr/bin/env python3
"""Draws Sherlock, the detective, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/sherlock.png, the picture in the README

Sherlock Holmes is a character from Arthur Conan Doyle's stories, which are in the public
domain. This Sherlock is an original chibi design made for Buddy Studio Desktop: nothing here
starts from a picture; every frame is drawn by this script, with the drawing tools in
tools/chibi_art.py. He wears a deerstalker with its ear flaps tied up, and a tweed Inverness
coat with its short cape, and he is never without his magnifying glass.

Each clip is a function of time that returns a pose: where Sherlock is, which way he leans,
where his hands and feet are, his face, and what else is in the picture. render() draws a
pose. The cape, the coat tails and the bow on his hat follow his movements on springs.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bend, bump, lerp, mix, oval, ramp, smooth, spline, turn  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (58, 36, 30)                       # the outline: a deep warm brown, not black
SKIN, SKIN_SHADE, SKIN_LINE = (255, 226, 205), (240, 190, 166), (150, 92, 76)
HAIR, HAIR_SHADE, HAIR_LIGHT = (74, 50, 42), (50, 32, 28), (120, 88, 70)
TWEED, TWEED_SHADE, TWEED_LIGHT, TWEED_DARK = (176, 132, 86), (138, 98, 62), (212, 172, 120), (98, 66, 42)
HAT, HAT_SHADE, HAT_LIGHT = (166, 124, 80), (128, 90, 56), (204, 164, 112)
CAPE, CAPE_SHADE, CAPE_LIGHT = (150, 108, 70), (114, 78, 50), (186, 144, 98)
TROUSERS, TROUSERS_SHADE = (76, 72, 86), (54, 50, 64)
SHOE, SHOE_SHADE, SHOE_LIGHT = (70, 44, 32), (46, 28, 22), (140, 100, 78)
CRAVAT, CRAVAT_SHADE = (138, 36, 52), (100, 22, 38)
SHIRT = (248, 246, 240)
IRIS, IRIS_DARK = (96, 138, 176), (36, 56, 92)
BRASS, BRASS_SHADE, BRASS_LIGHT = (224, 178, 82), (170, 124, 48), (255, 232, 160)
GLASS = (196, 232, 255)
WOOD, WOOD_SHADE = (96, 56, 36), (64, 36, 24)
VIOLIN, VIOLIN_SHADE, VIOLIN_LIGHT = (176, 82, 40), (128, 54, 26), (226, 140, 72)
NOTE, NOTE_LINE = (255, 250, 236), (88, 60, 48)
PAPER, PAPER_LINE = (250, 244, 226), (120, 96, 70)

# ---------------------------------------------------------------- the figure (units)
# Feet at (0, 0), y downwards. Standing, he is about 300 units tall from his soles to the
# bow on his hat.
HIP_Y = -44.0
THIGH, SHIN = 21.0, 19.0
SHOULDER_Y = -104.0
UPPER, FORE = 23.0, 21.0
NECK = (4.0, -120.0)
HEAD = (8.0, -180.0)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,            # the whole figure
    crouch=0.0,                                     # how far the hips drop
    tilt=0.0, nod=0.0,                              # the head
    eyes="open", look=(0.0, 0.0), lid=0.0, brows=(0.0, 0.0), brow_y=0.0,
    mouth="smirk",
    front_hand=None, back_hand=None,                # where the hands are (None: hanging)
    front_grip="hold", back_grip="round",
    feet=((-14.0, 0.0), (14.0, 0.0)),               # front foot (his right), back foot
    seated=False,
    glass="hand",                                   # where the magnifying glass is: hand, eye, none
    glass_angle=-60.0,                              # which way it points, held in the hand
    reach=1.0,                                      # with glass="eye": how far the glass has come up to the eye
    violin=0.0,                                     # 1: playing the violin
    bow_x=0.0,                                      # the violin bow, along the strings
    cape=0.0, tails=0.0, bowtie=0.0,                # cloth swing (set by the springs)
    front=(), back=(),                              # things in front of and behind him
    hat_off=0.0,                                    # the hat tipped over the eyes (sleeping)
    flip=False,                                     # facing left instead (walking back)
    held=None,                                      # draw(cv, x, y, angle): something in his left hand
    hat_rider=None,                                 # "ride": the kitten lying on top of his hat
    kitten_t=0.0,
    back_front=False,                               # his left arm in front of his face (eating, say)
    front_elbow=1, back_elbow=1,                    # which way the elbows point (1: back, -1: forward)
)

VIEW = (-260.0, -470.0, 520.0, 490.0)               # left, top, width, height of the scene, in units
DENSITY = 1.0                                       # saved pixels per unit


def drop(p):
    """How far the upper body is lowered by a crouch (or by sitting down)."""
    return p["crouch"] * 0.85


def front_shoulder(p):
    return (-30.0, SHOULDER_Y + drop(p))


def back_shoulder(p):
    return (28.0, SHOULDER_Y - 2 + drop(p))


def hand_rest(side, p):
    """Where a hand hangs when it is not doing anything."""
    sx, sy = front_shoulder(p) if side == "front" else back_shoulder(p)
    return (sx - 6, sy + 40) if side == "front" else (sx + 8, sy + 39)


# ---------------------------------------------------------------- drawing the parts
def draw_leg(cv, hip, foot, p, near):
    """A leg in trousers, and its shoe. The knee bends forward (to the right), or up when he
    sits with his feet out in front. The shoe goes where the leg can reach."""
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - 9), outward=-1)
    foot = (ankle[0], ankle[1] + 9)
    art.limb(cv, [hip, knee, ankle], 19 if near else 18, TROUSERS, LINE, 3.0, 16,
             shade=TROUSERS_SHADE, light=mix(TROUSERS, (255, 255, 255), 0.18))
    # The shoe points the way he faces, a rounded toe with a shine.
    fx, fy = foot
    tip = 1 if near else 0.9
    shoe = spline([(fx - 13, fy - 2), (fx - 11, fy - 13), (fx + 4, fy - 15), (fx + 18 * tip, fy - 10),
                   (fx + 22 * tip, fy - 3), (fx + 14, fy + 1), (fx - 6, fy + 1)], n=6)
    m = cv.fill(shoe, SHOE, line=LINE, width=3.0)
    cv.shade(m, SHOE_SHADE, depth=5)
    cv.within(m, oval(fx + 10 * tip, fy - 10, 6, 2.6, -12), SHOE_LIGHT, alpha=0.85)
    cv.stroke([(fx - 12, fy - 1), (fx + 18 * tip, fy - 1)], mix(SHOE, LINE, 0.6), 1.6, alpha=0.7)


def draw_arm(cv, shoulder, target, p, near, grip="round", hold_angle=0.0, outward=1):
    """A coat sleeve from the shoulder to the hand at `target`, with a little white cuff.
    The elbow points back (outward=1) or forward (-1)."""
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=outward)
    sleeve = TWEED if near else mix(TWEED, TWEED_SHADE, 0.35)
    m = art.limb(cv, [shoulder, elbow, wrist], 17.0, sleeve, LINE, 3.0, 13, shade=TWEED_SHADE,
                 light=TWEED_LIGHT if near else None, caps=(False, True))
    cv.pattern(m, TWEED_DARK, 7.0, 0.9, angle=20, alpha=0.18)
    # The cuff.
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    cuff = [(wrist[0] - uy * 7.5 - ux * 2, wrist[1] + ux * 7.5 - uy * 2), (wrist[0] + uy * 7.5 - ux * 2, wrist[1] - ux * 7.5 - uy * 2),
            (wrist[0] + uy * 7 + ux * 3, wrist[1] - ux * 7 + uy * 3), (wrist[0] - uy * 7 + ux * 3, wrist[1] + ux * 7 + uy * 3)]
    cv.fill(cuff, SHIRT, line=LINE, width=2.2)
    hx, hy = wrist[0] + ux * 8.5, wrist[1] + uy * 8.5
    angle = math.degrees(math.atan2(uy, ux))
    art.hand(cv, hx, hy, 8.0, SKIN, SKIN_LINE, SKIN_SHADE, kind=grip, angle=angle + hold_angle, line_width=2.4)
    return (hx, hy), angle


def draw_magnifier(cv, hx, hy, angle, big=1.0, through=None):
    """The magnifying glass, its handle in the hand at (hx, hy), pointing along `angle`.
    Returns where the lens is and how big. `through` draws what is seen through the lens."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    r = 15.0 * big
    handle0 = (hx - ux * 8, hy - uy * 8)
    handle1 = (hx + ux * 14, hy + uy * 14)
    lx, ly = hx + ux * (16 + r), hy + uy * (16 + r)
    art.limb(cv, [handle0, handle1], 6.0, WOOD, LINE, 2.4, 5.0, shade=WOOD_SHADE)
    ferrule = [(handle1[0] - uy * 4.2, handle1[1] + ux * 4.2), (handle1[0] + uy * 4.2, handle1[1] - ux * 4.2),
               (handle1[0] + uy * 4.2 + ux * 5, handle1[1] - ux * 4.2 + uy * 5), (handle1[0] - uy * 4.2 + ux * 5, handle1[1] + ux * 4.2 + uy * 5)]
    cv.fill(ferrule, BRASS, line=LINE, width=2.0)
    lens = oval(lx, ly, r, r, n=56)
    glass = cv.mask(lens)
    if through is not None:
        through(glass, (lx, ly), r)
    cv.paint(glass, GLASS, 0.22)
    cv.within(glass, oval(lx - r * 0.35, ly - r * 0.35, r * 0.55, r * 0.32, -40), (255, 255, 255), 0.55)
    cv.stroke(art.arc(lx, ly, r * 0.72, r * 0.72, 200, 250, n=10), (255, 255, 255), 1.8, alpha=0.8)
    ring = cv.mask(oval(lx, ly, r + 4.2, r + 4.2, n=56)) - cv.mask(oval(lx, ly, r - 0.5, r - 0.5, n=56))
    cv.paint(ring.grown(cv.units(1.6)), LINE)
    cv.paint(ring, BRASS)
    cv.shade(ring, BRASS_SHADE, depth=3.0)
    cv.rim(ring, BRASS_LIGHT, depth=1.0)
    return (lx, ly), r


# ---- the violin
VIOLIN_AT = (8.0, -112.0)                  # the end under his chin
VIOLIN_TURN = 16.0                         # it points right and a little down
VIOLIN_SIZE = 1.5                          # (a chibi's violin is a big one)
BOW_TURN = -33.0                           # the bow, from the frog (in his hand) to its tip
BOW_LENGTH = 96.0
FROG_PATH = ((-14.0, -66.0), (2.0, -76.0)) # where the frog (and his hand) goes, up-bow to down-bow


def violin_point(p, u, v=0.0):
    """A point on the violin: `u` along it from the chin end, `v` across it."""
    a = math.radians(VIOLIN_TURN)
    x0, y0 = VIOLIN_AT[0], VIOLIN_AT[1] + drop(p)
    u, v = u * VIOLIN_SIZE, v * VIOLIN_SIZE
    return (x0 + u * math.cos(a) - v * math.sin(a), y0 + u * math.sin(a) + v * math.cos(a))


def draw_violin(cv, p):
    """The violin, resting under his chin and pointing away to the right."""
    a = VIOLIN_TURN
    x0, y0 = violin_point(p, 0)
    cv.push(move=(x0, y0), rotate=a, scale=(VIOLIN_SIZE, VIOLIN_SIZE))
    # Body: two bouts and a waist, in varnished wood.
    body = spline([(0, 0), (2, -11), (10, -13), (17, -9), (20, -7), (24, -9), (32, -11), (38, -7), (39, 0),
                   (38, 7), (32, 11), (24, 9), (20, 7), (17, 9), (10, 13), (2, 11)], n=6)
    m = cv.fill(body, VIOLIN, line=LINE, width=2.4)
    cv.shade(m, VIOLIN_SHADE, depth=5)
    cv.within(m, oval(28, -4, 7, 3, -10), VIOLIN_LIGHT, alpha=0.8)
    cv.within(m, oval(9, -6, 5, 2.4, -10), VIOLIN_LIGHT, alpha=0.7)
    for side in (-1, 1):                                  # f-holes
        cv.brush(spline([(17, side * 5.5 - 1.5), (20, side * 4.5), (23, side * 5.5 + 1.5)], closed=False, n=4), LINE, 1.2, 1.2, taper=0.2)
    cv.fill(oval(2, 0, 4, 6), (40, 26, 22), line=LINE, width=1.6)       # chinrest
    cv.fill([(16, -6), (18, -6), (18, 6), (16, 6)], (236, 214, 170), line=LINE, width=1.0)   # bridge
    # Fingerboard, neck and scroll.
    cv.fill([(22, -2.6), (56, -2.0), (56, 2.0), (22, 2.6)], (36, 28, 30), line=LINE, width=1.6)
    cv.fill(spline([(55, -3), (60, -4.5), (63, -2), (62, 2), (58, 3.5), (55, 3)], n=4), VIOLIN, line=LINE, width=1.8)
    cv.stroke(art.arc(60, 0, 2.2, 2.2, 0, 300, n=10), LINE, 1.0)
    for v in (-1.2, -0.4, 0.4, 1.2):                      # strings
        cv.stroke([(5, v * 1.4), (56, v)], (236, 236, 236), 0.5, alpha=0.9)
    cv.pop()


def bow_frog(p):
    """Where the bow's frog (and his hand) is. The bow slides along itself, through the strings
    between the bridge and the fingerboard: `bow_x` 0 is the end of an up-bow, 1 a down-bow."""
    (x0, y0), (x1, y1) = FROG_PATH
    return lerp(x0, x1, p["bow_x"]), lerp(y0, y1, p["bow_x"]) + drop(p)


def draw_bow(cv, p):
    fx, fy = bow_frog(p)
    a = math.radians(BOW_TURN)
    ux, uy = math.cos(a), math.sin(a)
    tip = (fx + ux * BOW_LENGTH, fy + uy * BOW_LENGTH)
    hair0, hair1 = (fx + uy * 4.5, fy - ux * 4.5), (tip[0] - uy * 0.5, tip[1] + ux * 0.5)
    cv.stroke([hair0, hair1], LINE, 3.4)
    cv.stroke([hair0, hair1], (246, 240, 222), 1.6)
    cv.stroke([(fx, fy), tip], LINE, 4.6)
    cv.stroke([(fx, fy), tip], (132, 78, 44), 2.4)
    cv.fill(oval(tip[0], tip[1], 2.6, 2.6, n=12), (246, 240, 222), line=LINE, width=1.2)
    cv.fill(oval(fx + uy * 2.5, fy - ux * 2.5, 4.8, 3.4, BOW_TURN), (40, 26, 22), line=LINE, width=1.4)


def draw_body(cv, p):
    """The coat, its cape, and the cravat at his throat."""
    crouch = p["crouch"]
    top = SHOULDER_Y + drop(p)
    sway = p["tails"]
    # The coat, down to just above the shoes, flaring a little, its tails swinging. Sitting
    # down, it spreads on the floor.
    hem = -4.0 if p["seated"] else -31 + crouch * 0.4
    flare = 10.0 if p["seated"] else 0.0
    front_hem = 22.0 if p["seated"] else 54.0
    coat = spline([(-36, top - 10), (-50, top + 18), (-58 - flare * 0.4, hem - 18), (-62 - flare + sway * 0.6, hem - 2),
                   (-34 + sway * 0.4, hem + 3), (0, hem + 1), (front_hem * 0.55 + sway * 0.2, hem + 3),
                   (front_hem + sway * 0.4, hem - 1 - flare * 0.4), (front_hem - 2, hem - 22), (44, top + 18), (32, top - 10),
                   (0, top - 14)], n=8)
    m = cv.fill(coat, TWEED, line=LINE, width=3.2)
    cv.pattern(m, TWEED_DARK, 9.0, 1.0, angle=0, alpha=0.16)
    cv.pattern(m, TWEED_DARK, 9.0, 1.0, angle=90, alpha=0.16)
    cv.shade(m, TWEED_SHADE, depth=12, soft=2)
    cv.rim(m, TWEED_LIGHT, depth=2.0, alpha=0.6)
    # Where the coat opens down the front, and its buttons.
    cv.stroke(spline([(20, top + 30), (22, hem - 12), (24, hem + 2)], closed=False, n=6), LINE, 2.2)
    for k, by in enumerate((top + 52, top + 68)):
        b = cv.fill(oval(29, by, 3.4, 3.4, n=20), TWEED_DARK, line=LINE, width=1.6)
        cv.within(b, oval(28, by - 1, 1.4, 1.2, n=12), TWEED_LIGHT)
    # The shirt and cravat, in the opening at the throat.
    vee = [(2, top - 14), (24, top - 14), (20, top + 26), (12, top + 34), (6, top + 24)]
    cv.fill(spline(vee, n=4), SHIRT, line=LINE, width=2.0)
    knot = spline([(6, top - 6), (19, top - 7), (20, top + 3), (13, top + 8), (5, top + 3)], n=5)
    km = cv.fill(knot, CRAVAT, line=LINE, width=2.2)
    cv.shade(km, CRAVAT_SHADE, depth=3)
    tail = spline([(8, top + 6), (17, top + 7), (19, top + 22), (13, top + 30), (8, top + 20)], n=5)
    tm = cv.fill(tail, CRAVAT, line=LINE, width=2.2)
    cv.shade(tm, CRAVAT_SHADE, depth=3)
    cv.within(tm, oval(13, top + 14, 2.2, 2.2, n=12), BRASS)                 # a tie pin
    # The cape: a short shoulder cape that swings when he moves, open at the front.
    sw = p["cape"]
    cape_hem = top + 48
    left_half = spline([(4, top - 16), (-24, top - 14), (-48, top + 4), (-62 + sw * 0.8, cape_hem - 6),
                        (-44 + sw * 0.6, cape_hem + 3), (-16 + sw * 0.45, cape_hem + 4), (6 + sw * 0.35, cape_hem - 1),
                        (8, top + 20)], n=8)
    right_half = spline([(22, top - 16), (40, top - 10), (54, top + 8), (60 + sw * 0.5, cape_hem - 8),
                         (44 + sw * 0.4, cape_hem - 2), (26 + sw * 0.35, cape_hem - 2), (20, top + 22)], n=8)
    for half in (right_half, left_half):
        cm = cv.fill(half, CAPE, line=LINE, width=3.2)
        cv.pattern(cm, TWEED_DARK, 9.0, 1.0, angle=0, alpha=0.16)
        cv.pattern(cm, TWEED_DARK, 9.0, 1.0, angle=90, alpha=0.16)
        cv.shade(cm, CAPE_SHADE, depth=10, soft=1.5)
        cv.rim(cm, CAPE_LIGHT, depth=2.2, alpha=0.7)
        cv.soft(cm, oval(12, top - 18, 46, 14), CAPE_SHADE, blur=6, alpha=0.8)       # under the chin
    # Folds in the cape.
    for fx in (-36, -16):
        cv.brush(spline([(fx + 6, top + 14), (fx + 3, top + 32), (fx - 1 + sw * 0.3, cape_hem - 1)], closed=False, n=5),
                 CAPE_SHADE, 2.8, 0.6, taper=0.2, alpha=0.8)
    cv.brush(spline([(44, top + 16), (48, top + 30), (50 + sw * 0.3, cape_hem - 6)], closed=False, n=5), CAPE_SHADE, 2.4, 0.6, taper=0.2, alpha=0.7)
    return m


def draw_collar(cv, p):
    """The coat's turned-up collar, standing behind the head (the head hides its middle)."""
    top = SHOULDER_Y + drop(p)
    collar = spline([(-30, top - 4), (-44, top - 30), (-30, top - 40), (14, top - 44), (46, top - 34), (44, top - 6),
                     (14, top - 14)], n=6)
    m = cv.fill(collar, CAPE_SHADE, line=LINE, width=2.8)
    cv.pattern(m, TWEED_DARK, 9.0, 1.0, angle=0, alpha=0.2)
    cv.shade(m, mix(CAPE_SHADE, LINE, 0.25), depth=6)


def draw_head(cv, p, glass_eye=None):
    """The head: back of the hat, hair, face, ear, eyes, mouth, front of the hair, hat."""
    hx, hy = HEAD
    hy += drop(p)
    cv.push(rotate=p["tilt"], about=(NECK[0], NECK[1] + drop(p)), move=(0, p["nod"]))
    # The back brim of the deerstalker, behind the head.
    back_brim = spline([(hx - 26, hy - 50), (hx - 68, hy - 52), (hx - 100, hy - 38), (hx - 104, hy - 26),
                        (hx - 86, hy - 26), (hx - 58, hy - 34), (hx - 26, hy - 38)], n=6)
    bm = cv.fill(back_brim, HAT_SHADE, line=LINE, width=3.0)
    cv.pattern(bm, TWEED_DARK, 8.0, 1.0, angle=10, alpha=0.2)
    # Hair at the back of the head.
    back_hair = spline([(hx - 58, hy - 42), (hx - 72, hy - 12), (hx - 66, hy + 18), (hx - 50, hy + 32),
                        (hx - 30, hy + 10), (hx - 30, hy - 40)], n=6)
    hm = cv.fill(back_hair, HAIR, line=LINE, width=3.0)
    cv.shade(hm, HAIR_SHADE, depth=6)
    # The head: a big round skull and a soft chin a little to the right (he looks right).
    face = spline([(hx - 6, hy - 64), (hx + 42, hy - 54), (hx + 66, hy - 22), (hx + 66, hy + 10),
                   (hx + 54, hy + 34), (hx + 34, hy + 52), (hx + 14, hy + 58), (hx - 10, hy + 54),
                   (hx - 38, hy + 40), (hx - 58, hy + 16), (hx - 66, hy - 16), (hx - 52, hy - 50)], n=8)
    fm = cv.fill(face, SKIN, line=SKIN_LINE, width=3.0)
    cv.shade(fm, SKIN_SHADE, depth=8, soft=3)
    cv.soft(fm, oval(hx - 10, hy - 50, 70, 16), SKIN_SHADE, blur=8, alpha=0.7)     # the shadow of the hat
    # The ear (his right, on our left).
    ex, ey = hx - 56, hy + 6
    em = cv.fill(spline([(ex + 6, ey - 14), (ex - 6, ey - 14), (ex - 12, ey), (ex - 6, ey + 14), (ex + 6, ey + 12)], n=5),
                 SKIN, line=SKIN_LINE, width=2.6)
    cv.shade(em, SKIN_SHADE, depth=4)
    cv.stroke(spline([(ex + 1, ey - 7), (ex - 5, ey - 2), (ex - 2, ey + 7)], closed=False, n=4), SKIN_LINE, 1.6, alpha=0.8)
    # The hair at the side, falling over the top of the ear in two locks.
    side = spline([(hx - 34, hy - 46), (hx - 38, hy - 22), (hx - 44, hy - 4), (hx - 42, hy + 12), (hx - 50, hy - 2),
                   (hx - 56, hy + 6), (hx - 62, hy - 6), (hx - 70, hy - 28), (hx - 66, hy - 46)], n=6)
    sm = cv.fill(side, HAIR, line=LINE, width=2.6)
    cv.shade(sm, HAIR_SHADE, depth=5)
    cv.brush(spline([(hx - 58, hy - 40), (hx - 54, hy - 24), (hx - 52, hy - 10)], closed=False, n=4), HAIR_LIGHT, 2.6, 0.8, taper=0.3, alpha=0.8)
    # The face.
    draw_face(cv, p, hx, hy, glass_eye)
    # The fringe, under the hat: locks sweeping to the right, tips curling down.
    fringe = spline([(hx - 60, hy - 34), (hx - 44, hy - 14), (hx - 34, hy - 30), (hx - 20, hy - 12), (hx - 10, hy - 30),
                     (hx + 6, hy - 14), (hx + 12, hy - 32), (hx + 30, hy - 22), (hx + 36, hy - 40), (hx - 20, hy - 46)], n=7)
    frm = cv.fill(fringe, HAIR, line=LINE, width=2.6)
    cv.shade(frm, HAIR_SHADE, depth=4)
    for a, b in (((hx - 40, hy - 34), (hx - 34, hy - 22)), ((hx - 16, hy - 34), (hx - 12, hy - 22)), ((hx + 8, hy - 36), (hx + 14, hy - 26))):
        cv.brush([a, b], HAIR_LIGHT, 2.4, 0.6, taper=0.3, alpha=0.75)
    draw_brows(cv, p, hx, hy)
    draw_hat(cv, p, hx, hy)
    cv.pop()


def draw_brows(cv, p, hx, hy):
    """Brows: straight and sharp, a detective's. They show over the fringe."""
    eye_y = hy + 6
    by = eye_y - 25 + p["brow_y"]
    art.brow(cv, hx - 11, by - p["brows"][0] * 6, 23, -6 + p["brows"][0] * 12, HAIR_SHADE, 5.4, far=False, arch=0.10)
    art.brow(cv, hx + 42, by - 1 - p["brows"][1] * 6, 17, -8 + p["brows"][1] * 12, HAIR_SHADE, 4.8, far=True, arch=0.10)


def magnified_eye(cv, p, head, center, r, zoom=1.45):
    """What is seen through the glass held to his eye: his eye, much bigger."""
    hx, hy = head
    lx, ly = center
    cv.paint(cv.mask(oval(lx, ly, r + 1, r + 1, n=40)), SKIN)
    ex, ey = hx - 10, hy + 6
    cv.push(move=(lx - ex, ly - ey), about=(ex, ey), scale=(zoom, zoom))
    look = p["look"]
    art.eye(cv, ex, ey, 13.5, 17.5, p["eyes"] if isinstance(p["eyes"], str) else p["eyes"][0], look, IRIS, IRIS_DARK, LINE, p["lid"])
    art.brow(cv, ex - 1, ey - 25 + p["brow_y"] - p["brows"][0] * 6, 23, -6 + p["brows"][0] * 12, HAIR_SHADE, 5.4, arch=0.10)
    cv.pop()


def draw_face(cv, p, hx, hy, glass_eye=None):
    """Eyes, brows, nose and mouth, on a face turned a little to the right."""
    cv.skin = SKIN
    look = p["look"]
    eye_y = hy + 6
    near = (hx - 10, eye_y)
    far = (hx + 40, eye_y - 1)
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    art.eye(cv, near[0], near[1], 13.5, 17.5, kinds[0], look, IRIS, IRIS_DARK, LINE, p["lid"], far=False)
    art.eye(cv, far[0], far[1], 10.5, 16.5, kinds[1], look, IRIS, IRIS_DARK, LINE, p["lid"], far=True)
    if glass_eye is not None:
        neck = (NECK[0], NECK[1] + p["crouch"] * 0.85)
        nx_, ny_ = turn(near[0], near[1], p["tilt"], neck)
        glass_eye["near"] = (nx_, ny_ + p["nod"])
        glass_eye["head"] = (hx, hy)
    # The nose: a small, rather fine one.
    nx, ny = hx + 22, eye_y + 18
    cv.brush(spline([(nx - 1, ny - 7), (nx + 4, ny + 1), (nx - 1, ny + 3)], closed=False, n=4), SKIN_LINE, 2.2, 1.4, taper=0.3, alpha=0.9)
    # The mouth.
    art.mouth(cv, hx + 20, eye_y + 34, p["mouth"], 15, SKIN_LINE)


def draw_hat(cv, p, hx, hy):
    """The deerstalker: its crown in panels, the front brim, the ear flaps tied up on top."""
    tip = p["hat_off"]                       # tipped forward over the eyes, asleep
    cv.push(rotate=12 * tip, about=(hx, hy - 40), move=(0, 10 * tip))
    base = hy - 40
    crown = spline([(hx - 74, base + 2), (hx - 76, base - 24), (hx - 56, base - 52), (hx - 4, base - 64),
                    (hx + 48, base - 54), (hx + 72, base - 28), (hx + 74, base + 2), (hx + 40, base + 8),
                    (hx, base + 10), (hx - 40, base + 8)], n=8)
    m = cv.fill(crown, HAT, line=LINE, width=3.2)
    cv.pattern(m, TWEED_DARK, 8.0, 1.1, angle=0, alpha=0.22)
    cv.pattern(m, TWEED_DARK, 8.0, 1.1, angle=90, alpha=0.22)
    cv.pattern(m, TWEED_LIGHT, 16.0, 1.0, angle=0, alpha=0.2, offset=4)
    cv.shade(m, HAT_SHADE, depth=14, soft=3)
    cv.rim(m, HAT_LIGHT, depth=2.6)
    # Seams between the panels.
    for sx in (-34, 20):
        seam = spline([(hx - 4, base - 62), (hx + sx * 0.7, base - 40), (hx + sx, base + 6)], closed=False, n=6)
        cv.stroke(seam, mix(HAT_SHADE, LINE, 0.4), 1.8, alpha=0.8)
    # The ear flap on our side, folded up and tied at the top.
    flap = spline([(hx - 62, base - 8), (hx - 66, base - 34), (hx - 44, base - 54), (hx - 14, base - 58),
                   (hx - 20, base - 34), (hx - 30, base - 10)], n=6)
    fm = cv.fill(flap, HAT, line=LINE, width=2.8)
    cv.pattern(fm, TWEED_DARK, 8.0, 1.1, angle=0, alpha=0.22)
    cv.pattern(fm, TWEED_DARK, 8.0, 1.1, angle=90, alpha=0.22)
    cv.shade(fm, HAT_SHADE, depth=6)
    cv.stroke(spline([(hx - 56, base - 10), (hx - 58, base - 32), (hx - 40, base - 48), (hx - 22, base - 52)], closed=False, n=5),
              mix(HAT_SHADE, LINE, 0.3), 1.4, alpha=0.7)                       # stitching
    # The bow that ties the flaps, on top.
    bw = p["bowtie"]
    bx, by = hx - 6, base - 62
    for side in (-1, 1):
        loop = spline([(bx, by), (bx + side * 11, by - 8 + bw * side), (bx + side * 16, by - 2 + bw * side), (bx + side * 10, by + 4)], n=5)
        lm = cv.fill(loop, HAT_SHADE, line=LINE, width=2.2)
        cv.shade(lm, mix(HAT_SHADE, LINE, 0.3), depth=3)
    cv.fill(oval(bx, by, 4.5, 4.0, n=16), HAT_SHADE, line=LINE, width=2.0)
    if p["hat_rider"]:
        kitten(cv, hx - 4, base - 62, p["hat_rider"], p["kitten_t"], (0.4, 0.6), -1)
    # The front brim, over the forehead.
    brim = spline([(hx + 14, base + 2), (hx + 56, base), (hx + 98, base + 10), (hx + 104, base + 20),
                   (hx + 82, base + 24), (hx + 48, base + 18), (hx + 14, base + 14)], n=6)
    bm = cv.fill(brim, HAT, line=LINE, width=3.0)
    cv.pattern(bm, TWEED_DARK, 8.0, 1.0, angle=8, alpha=0.2)
    cv.shade(bm, HAT_SHADE, depth=6, away=(0.0, -1.0))
    cv.rim(bm, HAT_LIGHT, depth=1.8)
    cv.pop()


def render(pose, density=DENSITY):
    """One frame: Sherlock in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    q = p["squash"]
    flip = -1.0 if p["flip"] else 1.0
    cv.push(move=(p["x"], p["y"]), rotate=p["lean"], scale=(flip * (1 + q * 0.6), 1 - q))
    held = p["held"]
    # His left arm, behind him (or in front, when it brings something to his face).
    bs = back_shoulder(p)
    back_target = p["back_hand"] or hand_rest("back", p)
    if not p["back_front"]:
        hand_at, angle = draw_arm(cv, bs, back_target, p, False, p["back_grip"], outward=p["back_elbow"])
        if held:
            held(cv, *hand_at, angle)
    # Legs.
    hip_y = HIP_Y + p["crouch"]
    forward = 12.0 if p["seated"] else 0.0
    (fx, fy), (bx, by) = p["feet"]
    draw_leg(cv, (10 + forward, hip_y), (bx, by), p, near=False)
    draw_leg(cv, (-12 + forward, hip_y), (fx, fy), p, near=True)
    draw_body(cv, p)
    draw_collar(cv, p)
    if p["violin"] > 0:
        draw_violin(cv, p)
    glass_eye = {}
    draw_head(cv, p, glass_eye)
    if p["back_front"]:
        hand_at, angle = draw_arm(cv, bs, back_target, p, True, p["back_grip"], outward=p["back_elbow"])
        if held:
            held(cv, *hand_at, angle)
    # His right arm, in front, with the magnifying glass.
    fs = front_shoulder(p)
    target = p["front_hand"] or hand_rest("front", p)
    if p["glass"] == "eye":
        # The lens over his near eye (`reach` of the way there from where the hand was): the
        # hand goes where that puts it.
        ex, ey = glass_eye["near"]
        a = math.radians(p["glass_angle"])
        at_eye = (ex - math.cos(a) * 37.8, ey - math.sin(a) * 37.8)
        target = (lerp(target[0], at_eye[0], p["reach"]), lerp(target[1], at_eye[1], p["reach"]))
    if p["violin"] > 0:
        draw_bow(cv, p)
        target = bow_frog(p)
    (hx, hy), angle = draw_arm(cv, fs, target, p, True, p["front_grip"], outward=p["front_elbow"])
    if p["glass"] == "hand":
        draw_magnifier(cv, hx, hy, p["glass_angle"])
    elif p["glass"] == "eye":
        def through(glass, center, r):
            cv.clip = glass
            magnified_eye(cv, p, glass_eye["head"], center, r)
            cv.clip = None
        draw_magnifier(cv, hx, hy, p["glass_angle"], big=lerp(1.0, 1.45, smooth(p["reach"], 0.5, 1.0)),
                       through=through if p["reach"] >= 0.98 else None)
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


STANDING = {}


# ---------------------------------------------------------------- little things in the scene
KITTEN, KITTEN_SHADE, KITTEN_STRIPE = (240, 164, 92), (208, 124, 64), (198, 108, 52)
KITTEN_WHITE, KITTEN_LINE, KITTEN_EYE = (255, 248, 236), (96, 52, 34), (118, 186, 92)


def exclaim(cv, x, y, size, alpha=1.0, tilt=10.0, mark="!"):
    """A "!" (or a "?") over someone's head, white with a dark outline."""
    cv.push(rotate=tilt, about=(x, y))
    if mark == "!":
        bar = art.spline([(x - size * 0.16, y - size), (x + size * 0.16, y - size), (x + size * 0.07, y - size * 0.25),
                          (x - size * 0.07, y - size * 0.25)], n=3)
        shapes = [bar, oval(x, y, size * 0.13, size * 0.13, n=16)]
        for sh in shapes:
            m = cv.mask(sh)
            cv.paint(m.grown(cv.units(2.2)), LINE, alpha)
            cv.paint(m, (255, 255, 255), alpha)
    else:
        curve = spline([(x - size * 0.34, y - size * 0.72), (x - size * 0.10, y - size), (x + size * 0.30, y - size * 0.80),
                        (x + size * 0.12, y - size * 0.48), (x, y - size * 0.30)], closed=False, n=6)
        cv.paint(cv.line_mask(curve, size * 0.18 + 4.4), LINE, alpha)
        cv.paint(cv.line_mask(curve, size * 0.18), (255, 255, 255), alpha)
        m = cv.mask(oval(x, y, size * 0.11, size * 0.11, n=16))
        cv.paint(m.grown(cv.units(2.2)), LINE, alpha)
        cv.paint(m, (255, 255, 255), alpha)
    cv.pop()


def paw_print(cv, x, y, alpha):
    """A kitten's paw print on the floor, seen from the side (so flattened)."""
    col = (150, 104, 76)
    cv.paint(cv.mask(oval(x, y, 4.6, 1.9)), col, alpha)
    for k, (dx, dy) in enumerate(((-4.6, -2.6), (-1.6, -3.7), (1.8, -3.7), (4.8, -2.6))):
        cv.paint(cv.mask(oval(x + dx, y + dy, 1.5, 0.8)), col, alpha)


def kitten(cv, x, y, kind="sit", t=0.0, look=(0.0, 0.0), facing=1, eyes="open", s=1.0):
    """A small ginger kitten standing on (x, y): sit, wash (licking a paw), walk, jump, or ride
    (lying down, on top of a hat)."""
    cv.push(move=(x, y), scale=(facing * s, s))
    f = KITTEN
    if kind in ("sit", "wash"):
        tail = spline([(-10, -6), (-22, -4), (-26, -14), (-20, -24 + 3 * math.sin(t * 5))], closed=False, n=6)
        cv.paint(cv.line_mask(tail, 7.6 + 4.4), KITTEN_LINE)
        cv.paint(cv.line_mask(tail, 7.6), f)
        body = spline([(-14, -2), (-16, -14), (-8, -26), (6, -27), (13, -16), (12, -2)], n=6)
        m = cv.fill(body, f, line=KITTEN_LINE, width=2.4)
        cv.shade(m, KITTEN_SHADE, depth=4)
        cv.within(m, oval(6, -14, 6, 10), KITTEN_WHITE)
        for sx in (-10, -5):
            cv.brush([(sx, -24), (sx - 1, -16)], KITTEN_STRIPE, 2.4, 0.6, taper=0.2)
        paws = [(-3, -1.5), (7, -1.5)]
        if kind == "wash":
            paws = [(-3, -1.5)]
            paw = (10, -36 + 1.5 * math.sin(t * 12))
            cv.fill(oval(paw[0], paw[1], 4.2, 3.6), KITTEN_WHITE, line=KITTEN_LINE, width=1.8)
        for px, py in paws:
            cv.fill(oval(px, py, 4.4, 3.2), KITTEN_WHITE, line=KITTEN_LINE, width=1.8)
        head_at = (6, -38)
    elif kind == "walk":
        step = math.sin(t * 2 * math.pi / 0.4)
        tail = spline([(-14, -14), (-24, -22), (-24, -34), (-18, -40)], closed=False, n=6)
        cv.paint(cv.line_mask(tail, 6.8 + 4.4), KITTEN_LINE)
        cv.paint(cv.line_mask(tail, 6.8), f)
        for lx, ph in ((-10, 1), (8, -1), (-6, -1), (12, 1)):
            leg = [(lx, -10), (lx + 3 * ph * step, -1)]
            cv.paint(cv.line_mask(leg, 5.4 + 4.0), KITTEN_LINE)
            cv.paint(cv.line_mask(leg, 5.4), f)
        m = cv.fill(oval(0, -14, 17, 8.5), f, line=KITTEN_LINE, width=2.4)
        cv.shade(m, KITTEN_SHADE, depth=4)
        for sx in (-8, -2, 4):
            cv.brush([(sx, -21), (sx - 1, -15)], KITTEN_STRIPE, 2.2, 0.6, taper=0.2)
        head_at = (16, -24 - 1.5 * abs(step))
    elif kind == "jump":
        tail = spline([(-14, -12), (-26, -8), (-34, -10)], closed=False, n=5)
        cv.paint(cv.line_mask(tail, 6.8 + 4.4), KITTEN_LINE)
        cv.paint(cv.line_mask(tail, 6.8), f)
        for leg in ([(-12, -8), (-20, 2)], [(10, -16), (20, -22)]):
            cv.paint(cv.line_mask(leg, 5.4 + 4.0), KITTEN_LINE)
            cv.paint(cv.line_mask(leg, 5.4), f)
        m = cv.fill(oval(0, -12, 18, 8, -20), f, line=KITTEN_LINE, width=2.4)
        cv.shade(m, KITTEN_SHADE, depth=4)
        head_at = (16, -28)
    else:  # ride: lying on top of a hat, paws over the edge, tail hanging down
        tail = spline([(-12, -4), (-20, 2), (-22, 14), (-18, 22 + 2 * math.sin(t * 4))], closed=False, n=6)
        cv.paint(cv.line_mask(tail, 6.6 + 4.4), KITTEN_LINE)
        cv.paint(cv.line_mask(tail, 6.6), f)
        m = cv.fill(oval(-2, -7, 16, 8.5), f, line=KITTEN_LINE, width=2.4)
        cv.shade(m, KITTEN_SHADE, depth=4)
        for sx in (-10, -4, 2):
            cv.brush([(sx, -14), (sx - 1, -8)], KITTEN_STRIPE, 2.2, 0.6, taper=0.2)
        for px in (8, 14):
            cv.fill(oval(px, 1, 4.2, 3.0), KITTEN_WHITE, line=KITTEN_LINE, width=1.8)
        head_at = (12, -16)
    # The head: round, two ears, big green eyes, a white muzzle.
    hx, hy = head_at
    for side in (-1, 1):
        ear = [(hx + side * 4, hy - 9), (hx + side * 12, hy - 20), (hx + side * 13, hy - 5)]
        em = cv.fill(ear, f, line=KITTEN_LINE, width=2.2)
        cv.within(em, [(hx + side * 6, hy - 9), (hx + side * 11, hy - 16), (hx + side * 11.5, hy - 8)], (236, 150, 140), alpha=0.8)
    m = cv.fill(oval(hx, hy, 13, 11.5), f, line=KITTEN_LINE, width=2.4)
    cv.shade(m, KITTEN_SHADE, depth=4)
    cv.brush([(hx - 2, hy - 11), (hx - 1, hy - 6)], KITTEN_STRIPE, 2.0, 0.5, taper=0.2)
    cv.brush([(hx + 3, hy - 11), (hx + 3, hy - 6)], KITTEN_STRIPE, 2.0, 0.5, taper=0.2)
    cv.within(m, oval(hx + 2, hy + 5, 7.5, 5), KITTEN_WHITE)
    lx, ly = look
    for ex in (hx - 4.2, hx + 5.6):
        if eyes == "open":
            e = cv.fill(oval(ex + lx, hy + 0.5 + ly, 3.3, 3.8), KITTEN_EYE, line=KITTEN_LINE, width=1.4)
            cv.within(e, oval(ex + lx + 0.3, hy + 0.8 + ly, 1.3, 2.8), (30, 34, 30))
            cv.within(e, oval(ex + lx - 1.0, hy - 0.8 + ly, 1.1, 1.1, n=10), (255, 255, 255))
        else:
            cv.brush(spline([(ex - 3, hy + 1), (ex, hy - 1.5), (ex + 3, hy + 1)], closed=False, n=4), KITTEN_LINE, 1.6, 1.6, taper=0.2)
    cv.fill([(hx + 0.2, hy + 3.4), (hx + 2.8, hy + 3.4), (hx + 1.5, hy + 5)], (214, 120, 116), line=KITTEN_LINE, width=0.8)
    for k in (-1, 1):
        cv.stroke([(hx + 9, hy + 5 + k * 1.5), (hx + 17, hy + 4 + k * 3)], KITTEN_LINE, 0.7, alpha=0.7)
        cv.stroke([(hx - 6, hy + 5 + k * 1.5), (hx - 14, hy + 4 + k * 3)], KITTEN_LINE, 0.7, alpha=0.7)
    cv.pop()


def music(cv, x, y, size, alpha, double=False, tilt=-12):
    art.note(cv, x, y, size, NOTE, NOTE_LINE, alpha, double=double, tilt=tilt)


# ---------------------------------------------------------------- what Sherlock does
REST_F = (-36.0, -64.0)                  # where his hands hang
REST_B = (36.0, -67.0)
CHIN = (24.0, -116.0)                    # a hand at his chin (when thinking)
SEAT = dict(seated=True, crouch=30.0, feet=((36.0, 0.0), (50.0, -2.0)))


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def walk_feet(t, period=0.44, stride=36.0, lift=10.0):
    """Both feet through a walking step, on the spot: the foot on the ground slides back as
    fast as the mate is carried along, the other swings forward through the air."""
    feet = []
    for base, off in ((-14.0, 0.0), (14.0, 0.5)):
        f = (t / period + off) % 1.0
        if f < 0.5:
            x, y = stride / 2 - stride * (f / 0.5), 0.0
        else:
            u = (f - 0.5) / 0.5
            x, y = -stride / 2 + stride * (u * u * (3 - 2 * u)), -lift * math.sin(math.pi * u)
        feet.append((base + x, y))
    return tuple(feet)


def idle(t):
    """Standing about. Blinks, raises his glass to his eye and looks this way and that through
    it, lowers it, and strokes his chin, thinking. (The app adds the breathing.)"""
    p = dict(eyes=blink(t, (1.0, 7.5)) or "open", mouth="smirk")
    up = smooth(t, 1.6, 2.2) * (1 - smooth(t, 4.4, 4.9))
    if up > 0:
        left = bump(t, 2.5, 0.25, 0.45, 0.25)
        right = bump(t, 3.4, 0.25, 0.5, 0.25)
        p.update(glass="eye", reach=up, glass_angle=lerp(-60, -92, up), look=(right - left, 0.2),
                 tilt=-4 * left + 5 * right, brows=(0.7 * up, -0.3 * up))
        if up > 0.9:
            p.update(mouth="o", eyes=("wide", "half"))
    think = smooth(t, 5.3, 5.8) * (1 - smooth(t, 6.9, 7.3))
    if think > 0:
        p.update(back_front=think > 0.45, back_grip="fist", mouth="flat",
                 back_hand=(lerp(REST_B[0], CHIN[0], think), lerp(REST_B[1], CHIN[1], think)),
                 look=(0.7 * think, -0.8 * think), brows=(-0.3 * think, 0.6 * think), tilt=-4 * think)
        if p["eyes"] == "open":
            p["eyes"] = "half"
    return p


def walk(t, period=0.44):
    """A brisk walk, his coat and cape swinging, his glass at the ready."""
    w = 2 * math.pi * t / period
    return dict(feet=walk_feet(t, period), crouch=3.0, y=-3 * math.sin(w) ** 2, lean=3.0,
                front_hand=(REST_F[0] - 9 * math.cos(w), REST_F[1] + 2 * math.sin(w)),
                back_hand=(REST_B[0] + 9 * math.cos(w), REST_B[1] + 1), glass_angle=-60 + 10 * math.cos(w),
                cape=-7 + 2 * math.sin(2 * w), tails=-5 + 2 * math.sin(2 * w), bowtie=2 * math.sin(2 * w))


def sitting(t):
    """Sat down with his feet out in front. Examines his shoes through the glass, taps his toes,
    blinks. (The app adds the breathing.)"""
    wag = 3 * math.sin(2 * math.pi * t / 0.35) * bump(t, 4.2, 0.1, 0.7, 0.1)
    p = dict(SEAT, eyes=blink(t, (0.8, 5.0)) or "open", mouth="smile",
             feet=((36.0 + wag * 0.3, -abs(wag)), (50.0 - wag * 0.3, -2.0 - max(0.0, -wag))),
             front_hand=(-30.0, -40.0), back_hand=(32.0, -44.0), glass_angle=-40.0)
    up = smooth(t, 1.4, 1.9) * (1 - smooth(t, 3.3, 3.8))
    if up > 0:
        p.update(glass="eye", reach=up, glass_angle=lerp(-40, -84, up), look=(0.6 * up, 0.9 * up), tilt=6 * up,
                 brows=(0.6 * up, -0.2 * up))
        if up > 0.9:
            p["eyes"] = ("wide", "open")
            p["mouth"] = "o"
    return p


def asleep(t):
    """Dozing where he sits, his hat tipped over his eyes. The app adds the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    return dict(SEAT, hat_off=1.0, eyes="closed", mouth="o" if breath > 0.6 else "smile", nod=2 + 3 * breath, tilt=8.0,
                front_hand=(-28.0, -34.0), back_hand=(30.0, -40.0), glass_angle=-14.0, front_grip="hold")


def dance(t):
    """The clip shown during every built-in dance move: his glass waved up beside his head, a hop
    between the beats, a grin."""
    w = 2 * math.pi * t
    hop = math.sin(w) ** 2
    return dict(y=-12 * hop, squash=0.05 * (1 - hop) ** 6 - 0.03 * hop, lean=5 * math.sin(w), tilt=-5 * math.sin(w),
                eyes="happy", mouth="grin", front_hand=(-60 + 8 * math.sin(w), -136 + 5 * math.cos(2 * w)),
                glass_angle=-112 + 22 * math.sin(w), front_elbow=1,
                back_hand=(60, -126 - 14 * math.sin(w)), back_grip="open", back_front=True,
                feet=((-14, -6 * max(0.0, math.sin(w))), (14, -6 * max(0.0, -math.sin(w)))),
                cape=4 * math.sin(w), tails=3 * math.sin(w), bowtie=3 * math.cos(w))


def violin_solo(t):
    """Violin Solo, eight beats: he plays, eyes closed, swaying, and the notes float up."""
    beat = t / 0.5
    k, f = int(beat), beat - int(beat)
    stroke = smooth(f, 0.0, 0.9)
    sway = math.sin(math.pi * t)
    notes = []
    for i in range(8):
        age = t - (0.5 * i + 0.1)
        if 0 <= age < 1.5:
            u = age / 1.5
            nx, ny = 70 + 40 * u + 10 * math.sin(age * 5 + i), -120 - 150 * u
            notes.append(lambda cv, nx=nx, ny=ny, u=u, i=i: music(cv, nx, ny, 15, 1 - u ** 2, double=i % 3 == 1, tilt=-12 + 20 * math.sin(i)))
    return dict(violin=1.0, glass="none", back_front=True, back_hand=violin_point(BASE, 42, 2), back_grip="hold",
                bow_x=stroke if k % 2 == 0 else 1 - stroke, front_grip="hold",
                eyes="closed" if t < 3.2 else "happy", mouth="smile", brows=(0.6, 0.3),
                tilt=-6 + 3 * sway, lean=3 * sway, y=-2 * abs(math.sin(math.pi * beat)),
                feet=((-14, -5 * bump(f, 0.0, 0.1, 0.05, 0.25) * (k % 2)), (14, 0)),
                cape=2 * sway, tails=2 * sway, front=tuple(notes))


def elementary(t):
    """Elementary!, eight beats: he ponders, stroking his chin, a "?" over his head; then it
    comes to him: "!", a hop, and his glass held high."""
    p = dict(mouth="smirk")
    beat = t / 0.5
    f = beat - int(beat)
    front = []
    if t < 1.85:
        p.update(back_front=True, back_grip="fist", back_hand=(CHIN[0], CHIN[1] + 2 * math.sin(t * 9)),
                 eyes="half", look=(-0.6 if t < 0.9 else 0.6, -0.9), brows=(-0.4, 0.5), mouth="flat",
                 tilt=-4 if t < 0.9 else 3, feet=((-14, -4 * bump(f, 0.0, 0.08, 0.04, 0.2)), (14, 0)))
        qa = smooth(t, 0.2, 0.5) * (1 - smooth(t, 1.6, 1.85))
        front.append(lambda cv, qa=qa: exclaim(cv, 70, -300 + 4 * math.sin(t * 6), 34, qa, tilt=12 * math.sin(t * 3), mark="?"))
    elif t < 3.3:
        hop = math.sin(math.pi * ramp(t, 2.05, 2.55))
        raise_ = smooth(t, 1.85, 2.1)
        p.update(eyes="wide" if t < 2.1 else "happy", mouth="open" if t < 2.1 else "grin", brows=(1.0, 1.0),
                 y=-26 * hop, squash=0.08 * bump(t, 2.55, 0.03, 0.0, 0.15) - 0.04 * hop,
                 front_hand=(lerp(REST_F[0], -26, raise_), lerp(REST_F[1], -176, raise_)), glass_angle=lerp(-60, -96, raise_),
                 front_elbow=-1, back_hand=(lerp(REST_B[0], 62, raise_), lerp(REST_B[1], -136, raise_)), back_grip="fist",
                 back_front=raise_ > 0.5, tilt=-6 * raise_, cape=-6 * hop, tails=-4 * hop)
        ea = smooth(t, 1.85, 1.95) * (1 - smooth(t, 3.0, 3.3))
        front.append(lambda cv, ea=ea: exclaim(cv, 72, -306, 40 * (0.8 + 0.2 * smooth(t, 1.85, 2.0)), ea, tilt=10))
        burst = ramp(t, 1.85, 2.6)
        if burst < 1:
            for i in range(8):
                a = 2 * math.pi * i / 8
                d = 30 + 60 * burst
                front.append(lambda cv, a=a, d=d, b=burst: art.sparkle(cv, 72 + d * math.cos(a), -318 + d * math.sin(a) * 0.8,
                                                                       10 * (1 - b) + 3, (255, 222, 96), LINE, 1 - b))
    else:
        back = smooth(t, 3.3, 3.7)
        p.update(eyes="happy" if t < 3.6 else "open", mouth="smile" if t < 3.6 else "smirk",
                 front_hand=(lerp(-26, REST_F[0], back), lerp(-176, REST_F[1], back)), glass_angle=lerp(-96, -60, back),
                 back_hand=(lerp(62, REST_B[0], back), lerp(-136, REST_B[1], back)), back_front=back < 0.5, back_grip="fist")
    p["front"] = tuple(front)
    return p


# ---- On the Case: paw prints, a kitten, and a ride home on his hat
KITTEN_SITS = 156.0                         # where the kitten sits, at the end of its prints
STOP = 106.0                                # where Sherlock's sneaking stops
PRINTS = [(26 + 18 * i, -2.5 if i % 2 else 1.5) for i in range(8)]


def on_the_case(t):
    """On the Case, about ten seconds: he spots paw prints, follows them through his glass,
    crouched and sneaking, right to the kitten that made them. The kitten jumps up onto his hat,
    and he carries it home, then waves it goodbye."""
    p = dict(mouth="smirk")
    back, front = [], []
    fade = 1 - smooth(t, 8.6, 9.4)
    for px, py in PRINTS:
        back.append(lambda cv, px=px, py=py: paw_print(cv, px, py, 0.55 * fade))

    # -- the kitten
    def put_kitten(kind, x, y=0.0, look=(0.0, 0.0), facing=-1, eyes="open"):
        front.append(lambda cv: kitten(cv, x, y, kind, t, look, facing, eyes))
    hat_top = None
    if t < 1.4:
        put_kitten("walk", lerp(290, KITTEN_SITS, smooth(t, 0.0, 1.3)))
    elif t < 4.3:
        put_kitten("wash" if 1.8 < t < 3.6 else "sit", KITTEN_SITS, eyes="closed" if 2.0 < t < 3.4 else "open",
                   look=(-1.0, 0.0))
    elif t < 4.85:
        put_kitten("sit", KITTEN_SITS, look=(-1.2, -1.0))
        a = smooth(t, 4.3, 4.4) * (1 - smooth(t, 4.75, 4.85))
        front.append(lambda cv, a=a: exclaim(cv, KITTEN_SITS + 4, -64, 18, a, tilt=-10))
    elif t < 5.4:
        u = smooth(t, 4.85, 5.4)
        hat_top = (STOP + 4, -286)
        kx = lerp(KITTEN_SITS, hat_top[0], u)
        ky = lerp(0, hat_top[1], u) - 70 * math.sin(math.pi * u)
        put_kitten("jump", kx, ky, facing=-1)
    elif t < 8.0:
        p["hat_rider"] = "ride"
    elif t < 9.6:
        u = smooth(t, 8.0, 8.5)
        if u < 1:
            kx = lerp(4, 70, u)
            ky = lerp(-286, 0, u) - 50 * math.sin(math.pi * u)
            put_kitten("jump", kx, ky, facing=1)
        else:
            put_kitten("walk", lerp(70, 300, ramp(t, 8.5, 9.6)), facing=1)

    # -- Sherlock
    if t < 0.7:
        p.update(look=(0.6 * smooth(t, 0.2, 0.4), 0.9 * smooth(t, 0.2, 0.4)), eyes="wide" if 0.4 < t else "open",
                 brows=(0.5 * smooth(t, 0.3, 0.5), 0.0))
    elif t < 4.85:
        down = smooth(t, 0.7, 1.3)
        sneaking = ramp(t, 1.3, 4.3)
        x = STOP * smooth(t, 1.3, 4.3) if t < 4.3 else STOP
        period = 0.6
        speed = STOP / 3.0
        stride = speed * period / 2
        feet = walk_feet(t - 1.3, period, stride, 6.0) if 0 < sneaking < 1 else ((-14.0, 0.0), (14.0, 0.0))
        see = t >= 4.3
        p.update(x=x, crouch=14 * down, lean=8 * down, glass="eye", reach=down, glass_angle=lerp(-60, -70, down),
                 look=(1.0, 0.6) if see else (0.5, 0.9), eyes=("wide", "half") if see else ("open", "half"),
                 brows=(0.8, -0.2) if see else (0.5, -0.2), mouth="o" if see else "smirk", feet=feet,
                 cape=-3 * (0 < sneaking < 1), tilt=4 if not see else -2)
        if see:
            a = smooth(t, 4.3, 4.4) * (1 - smooth(t, 4.75, 4.85))
            front.append(lambda cv, a=a: exclaim(cv, STOP + 64, -300, 30, a, tilt=12))
    elif t < 5.9:
        up = smooth(t, 4.85, 5.3)
        p.update(x=STOP, crouch=14 * (1 - up), lean=8 * (1 - up), glass="eye", reach=1 - up, glass_angle=-70,
                 look=(0.2, -1.0), eyes="wide" if t < 5.45 else "happy", mouth="o" if t < 5.45 else "smile", brows=(1.0, 0.8),
                 squash=0.06 * bump(t, 5.4, 0.04, 0.0, 0.14))
    elif t < 8.0:
        u = ramp(t, 5.9, 8.0)
        period = 0.44
        speed = STOP / 2.1
        p.update(walk(t - 5.9, period), x=STOP * (1 - smooth(t, 5.9, 8.0)), flip=True, eyes="happy", mouth="smile",
                 look=(0.0, -0.6))
        p["feet"] = walk_feet(t - 5.9, period, speed * period / 2, 8.0) if 0 < u < 1 else ((-14.0, 0.0), (14.0, 0.0))
        p["cape"] = -4.0
        p["tails"] = -3.0
    else:
        wave_u = bump(t, 8.6, 0.25, 0.5, 0.3)
        p.update(eyes="happy" if t < 9.3 else "open", mouth="smile" if t < 9.3 else "smirk",
                 front_hand=(lerp(REST_F[0], -40, wave_u), lerp(REST_F[1], -148, wave_u) + 6 * math.sin(t * 14) * wave_u),
                 glass_angle=lerp(-60, -100, wave_u), front_elbow=-1 if wave_u > 0.3 else 1, look=(1.0 * smooth(t, 8.1, 8.4), 0.4))
    p["back"] = tuple(back)
    p["front"] = tuple(front)
    p["kitten_t"] = t
    return p


def carried(t):
    """Picked up: eyes wide, arms flailing, legs kicking, cape fluttering."""
    w = 2 * math.pi * t / 0.4
    return dict(eyes="wide", mouth="o", brows=(1.0, 1.0), lean=4 * math.sin(w),
                front_hand=(-56 + 6 * math.sin(w), -98 - 10 * math.sin(w)), back_hand=(70 - 6 * math.sin(w), -96 + 10 * math.sin(w)),
                glass_angle=-100 + 30 * math.sin(w), back_grip="open", back_front=True,
                feet=((-14 + 6 * math.sin(w), -8 - 6 * max(0, math.sin(w))), (16 - 6 * math.sin(w), -8 - 6 * max(0, -math.sin(w)))),
                cape=5 * math.sin(2 * w), tails=4 * math.sin(2 * w), bowtie=4 * math.sin(2 * w))


def falling(t):
    """Dropping through the air, arms up, the cape blown up."""
    w = 2 * math.pi * t / 0.24
    return dict(eyes="wide", mouth="open", brows=(1.0, 1.0), squash=-0.04, front_hand=(-48, -150 + 4 * math.sin(w)),
                back_hand=(62, -148 - 4 * math.sin(w)), back_grip="open", back_front=True, glass_angle=-110, front_elbow=-1,
                feet=((-16, -10), (16, -6)), cape=-12 + 2 * math.sin(w), tails=-8)


def prepare(poses, fps, loops):
    """Follow-through: the cape, the coat tails and the bow on his hat trail behind his
    movements and settle after them."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    for p, a, b in zip(poses, vx, vy):
        p["_vx"], p["_vy"] = a * (-1 if p.get("flip") else 1), b
    springs = {
        "cape": (lambda p, i: p.get("cape", 0.0) - 0.05 * p["_vx"] + 0.03 * p["_vy"], 2.4, 0.35),
        "tails": (lambda p, i: p.get("tails", 0.0) - 0.04 * p["_vx"], 2.8, 0.40),
        "bowtie": (lambda p, i: p.get("bowtie", 0.0) + 0.04 * p["_vy"], 3.6, 0.30),
    }
    return art.follow(poses, fps, loops, springs)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 15, 1.0),
    "walk": (None, walk, 0.44, 25, 1.0),
    "sit": (None, sitting, 6.0, 15, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Glass Wave", dance, 1.0, 20, 1.0),
    "dance_violin_solo": ("Violin Solo", violin_solo, 4.0, 20, 1.0),
    "dance_elementary": ("Elementary!", elementary, 4.0, 20, 1.0),
    "dance_on_the_case": ("On the Case", on_the_case, 9.6, 15, 0.7),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
}


SHOWCASE = [
    # The picture in the README (docs/sherlock.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.27, None),
    ("Glass Wave (every dance move)", "dance", 0.6, (200, 170, 90)),
    ("Violin Solo", "dance_violin_solo", 2.0, (130, 100, 210)),
    ("Elementary!", "dance_elementary", 2.0, (70, 170, 190)),
    ("On the Case", "dance_on_the_case", 6.6, (190, 110, 70)),
    ("Napping", "sleep", 2.0, None),
]


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "sherlock.png", SHOWCASE, CLIPS, render, VIEW, {},
                     prepare=prepare)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Sherlock", CLIPS, render, VIEW, DENSITY, {}, 172, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
