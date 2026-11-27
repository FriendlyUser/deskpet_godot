#!/usr/bin/env python3
"""Draws Dracula, the vampire count, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/dracula.png, the picture in the README

Count Dracula is the character of Bram Stoker's novel, which is in the public domain. This
Dracula is an original chibi design made for Buddy Studio Desktop, not any film's: nothing
here starts from a picture; every frame is drawn by this script, with the drawing tools in
tools/chibi_art.py. He has slicked-back hair with a widow's peak, pointed ears, ruby eyes and
two small fangs; a tailcoat over a red waistcoat, a white jabot with a ruby brooch, and a cape
with a tall collar, black outside and crimson inside, that opens like wings when he spreads
his arms. A small bat keeps him company.

Each clip is a function of time that returns a pose; render() draws a pose. The cape and the
bat's wings follow his movements on springs.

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
from chibi_art import bend, bump, lerp, mix, oval, ramp, rnd, smooth, spline, wave  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (42, 26, 48)                       # the outline: a deep violet
SKIN, SKIN_SHADE, SKIN_LINE = (250, 240, 240), (222, 204, 224), (128, 88, 116)
HAIR, HAIR_SHADE, HAIR_SHEEN = (38, 32, 52), (22, 18, 32), (104, 108, 168)
CAPE, CAPE_SHADE, CAPE_LIGHT = (34, 28, 44), (20, 16, 28), (84, 76, 110)
SLEEVE, SLEEVE_SHADE, SLEEVE_LIGHT = (66, 58, 86), (42, 36, 58), (120, 110, 150)
LINING, LINING_SHADE, LINING_LIGHT = (190, 30, 58), (130, 14, 40), (236, 84, 108)
COAT, COAT_SHADE, COAT_LIGHT = (48, 42, 62), (30, 26, 40), (96, 88, 124)
VEST, VEST_SHADE = (150, 24, 50), (104, 12, 36)
SHIRT, SHIRT_SHADE = (252, 250, 255), (214, 210, 232)
GOLD, GOLD_SHADE, GOLD_LIGHT = (240, 194, 90), (178, 128, 52), (255, 236, 168)
GEM, GEM_SHADE, GEM_LIGHT = (222, 30, 62), (150, 10, 40), (255, 150, 170)
TROUSERS, TROUSERS_SHADE = (50, 44, 62), (32, 28, 42)
SHOE, SHOE_SHADE, SHOE_LIGHT = (30, 26, 36), (16, 14, 20), (140, 134, 170)
IRIS, IRIS_DARK = (232, 44, 76), (112, 8, 36)
BAT, BAT_WING, BAT_INNER = (62, 50, 82), (78, 64, 104), (168, 100, 150)
SMOKE, SMOKE_LINE, SMOKE_SHADE = (232, 226, 242), (112, 100, 136), (198, 188, 218)
MOON, MOON_SHADE = (255, 244, 196), (236, 214, 150)
DRINK = (176, 20, 44)

# ---------------------------------------------------------------- the figure (units)
HIP_Y = -44.0
THIGH, SHIN = 21.0, 19.0
SHOULDER_Y = -104.0
UPPER, FORE = 23.0, 21.0
NECK = (4.0, -120.0)
HEAD = (8.0, -180.0)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0, crouch=0.0, flip=False,
    tilt=0.0, nod=0.0,
    eyes="open", look=(0.0, 0.0), lid=0.12, brows=(0.0, 0.0), frown=0.0, mouth="smirk", fangs=True,
    front_hand=None, back_hand=None, front_grip="round", back_grip="round",
    front_elbow=1, back_elbow=1, back_front=False,
    hold=(0.0, 0.0),                       # how far each hand holds the cape out (front, back), 0 to 1
    feet=((-14.0, 0.0), (14.0, 0.0)),
    seated=False, wrapped=0.0,             # the cape wrapped round him (sleeping), 0 to 1
    cape=0.0, flutter=0.0,                 # the cape's swing (set by the springs) and its ripple
    gone=0.0,                              # 1: he is not there (turned into bats or a bat)
    goblet=False, sip=0.0,                 # a goblet in his far hand, and how far it is raised
    bat_hangs="asleep",                    # his bat hanging from his collar: asleep, awake, or None (flying)
    front=(), back=(),
)

VIEW = (-260.0, -470.0, 520.0, 490.0)
DENSITY = 1.0


def drop(p):
    return p["crouch"] * 0.85


def hang_point(p):
    """Where his bat hangs from: the outer point of his collar, clear of his face."""
    return (86.0, SHOULDER_Y + drop(p) - 70.0)


def front_shoulder(p):
    return (-30.0, SHOULDER_Y + drop(p))


def back_shoulder(p):
    return (28.0, SHOULDER_Y - 2 + drop(p))


def hand_rest(side, p):
    sx, sy = front_shoulder(p) if side == "front" else back_shoulder(p)
    return (sx - 4, sy + 41) if side == "front" else (sx + 6, sy + 40)


# ---------------------------------------------------------------- drawing the parts
def draw_leg(cv, hip, foot, near):
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - 9), outward=-1)
    foot = (ankle[0], ankle[1] + 9)
    art.limb(cv, [hip, knee, ankle], 17 if near else 16, TROUSERS, LINE, 3.0, 14,
             shade=TROUSERS_SHADE, light=mix(TROUSERS, (255, 255, 255), 0.16))
    fx, fy = foot
    shoe = spline([(fx - 12, fy - 2), (fx - 10, fy - 12), (fx + 4, fy - 13), (fx + 16, fy - 8), (fx + 24, fy - 2),
                   (fx + 16, fy + 1), (fx - 6, fy + 1)], n=6)
    m = cv.fill(shoe, SHOE, line=LINE, width=3.0)
    cv.shade(m, SHOE_SHADE, depth=4)
    cv.within(m, oval(fx + 9, fy - 8, 7, 2.2, -10), SHOE_LIGHT, alpha=0.9)          # a polished shine


def draw_arm(cv, shoulder, target, near, grip="round", outward=1):
    """A black sleeve with a white ruffled cuff, and a pale hand."""
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=outward)
    sleeve = SLEEVE if near else mix(SLEEVE, SLEEVE_SHADE, 0.4)
    art.limb(cv, [shoulder, elbow, wrist], 16.5, sleeve, LINE, 3.0, 13, shade=SLEEVE_SHADE,
             light=SLEEVE_LIGHT if near else None, caps=(False, True))
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    # The ruffle: three soft scallops round the wrist.
    for k in (-1, 0, 1):
        cx, cy = wrist[0] + ux * 3 - uy * k * 5, wrist[1] + uy * 3 + ux * k * 5
        cv.fill(oval(cx, cy, 4.6, 4.2, n=16), SHIRT, line=LINE, width=1.8)
    hx, hy = wrist[0] + ux * 9, wrist[1] + uy * 9
    angle = math.degrees(math.atan2(uy, ux))
    art.hand(cv, hx, hy, 8.0, SKIN, SKIN_LINE, SKIN_SHADE, kind=grip, angle=angle, line_width=2.4)
    return (hx, hy), angle


def cape_flap(p, side, hand):
    """One half of the cape as (front edge, outer edge), top to bottom: hanging at his side,
    or, `hold` of the way, held out in his hand like a wing."""
    top = SHOULDER_Y + drop(p)
    sw = p["cape"] * (1 if side < 0 else 0.6)
    fl = p["flutter"]
    s = side
    hem = -4.0 if not p["seated"] else -2.0
    hang_front = [(s * 14, top - 12), (s * 20, top + 34), (s * 24, top + 70), (s * 26, hem)]
    hang_outer = [(s * 34, top - 14), (s * 52 + (sw if s < 0 else 0), top + 30), (s * 60 + sw * 1.4, top + 70),
                  (s * 64 + sw * 1.8 + fl, hem - 2)]
    hold = p["hold"][0] if side < 0 else p["hold"][1]
    if hold <= 0.001 or hand is None:
        return hang_front, hang_outer, 0.0
    hx, hy = hand
    out_front = [(s * 12, top - 12), (s * 10, top + 40), (s * 8, top + 80), (s * 8, hem)]
    out_outer = [(s * 30, top - 14), (hx + s * 2, hy - 2), (hx + s * 12 + fl, lerp(hy, hem, 0.55)), (hx * 0.92 + s * 6 + fl * 1.5, hem - 10)]
    front = [(lerp(a[0], b[0], hold), lerp(a[1], b[1], hold)) for a, b in zip(hang_front, out_front)]
    outer = [(lerp(a[0], b[0], hold), lerp(a[1], b[1], hold)) for a, b in zip(hang_outer, out_outer)]
    return front, outer, hold


def flap_shape(front, outer, scallops=3):
    """The flap's outline: down the front edge, along a scalloped hem like a bat's wing, up the
    outer edge."""
    f = spline(front, closed=False, n=8)
    o = spline(outer, closed=False, n=8)
    a, b = outer[-1], front[-1]
    hem = []
    for k in range(1, 2 * scallops):
        u = k / (2 * scallops)
        x, y = lerp(a[0], b[0], u), lerp(a[1], b[1], u)
        hem.append((x, y + (5.0 if k % 2 == 0 else -6.0)))
    return f + list(reversed(hem)) + list(reversed(o)), f, o


def draw_cape_back(cv, p):
    """The inside of the cape's back, crimson, seen between his legs and the two flaps."""
    top = SHOULDER_Y + drop(p)
    hem = -4.0 if not p["seated"] else -2.0
    back = spline([(-30, top + 20), (30, top + 20), (40, hem - 6), (20, hem), (0, hem - 6), (-20, hem), (-40, hem - 6)], n=6)
    m = cv.fill(back, LINING_SHADE, line=LINE, width=3.0)
    cv.soft(m, oval(0, top + 40, 40, 40), mix(LINING_SHADE, LINE, 0.4), blur=10, alpha=0.8)


def draw_flap(cv, p, side, hand):
    """A half of the cape: black outside; the crimson lining shows along the front edge, and
    all over it once it is held out."""
    front, outer, hold = cape_flap(p, side, hand)
    shape, f, o = flap_shape(front, outer)
    m = cv.fill(shape, CAPE, line=LINE, width=3.2)
    cv.shade(m, CAPE_SHADE, depth=10, soft=2)
    cv.rim(m, CAPE_LIGHT, depth=2.2, alpha=0.8)
    # The lining: from the front edge, `share` of the way across to the outer edge.
    share = lerp(0.22, 0.9, hold)
    inner = [(lerp(a[0], b[0], share), lerp(a[1], b[1], share)) for a, b in zip(front, outer)]
    lining = spline(front, closed=False, n=8) + list(reversed(spline(inner, closed=False, n=8)))
    lm = cv.mask(lining) & m
    cv.paint(lm, LINING)
    cv.shade(lm, LINING_SHADE, depth=8, soft=2)
    cv.rim(lm, LINING_LIGHT, depth=1.6, alpha=0.6)
    cv.stroke(spline(inner, closed=False, n=8), LINE, 1.6, alpha=0.65)
    # A fold or two.
    for u in (0.45, 0.72):
        fold = [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(front[1:], outer[1:])]
        cv.brush(spline(fold, closed=False, n=5), CAPE_SHADE if u > share else LINING_SHADE, 2.4, 0.5, taper=0.3, alpha=0.8)
    return m


def draw_collar(cv, p):
    """The tall collar, standing up behind his head: crimson inside, black at the edge."""
    top = SHOULDER_Y + drop(p)
    pts = [(-22, top - 6), (-54, top - 20), (-80, top - 74), (-70, top - 72), (-74, top - 104), (-56, top - 84),
           (-40, top - 92), (0, top - 70), (42, top - 90), (58, top - 82), (78, top - 102), (76, top - 70), (86, top - 70),
           (58, top - 18), (24, top - 6)]
    outline = []
    for i in range(len(pts)):                # straight edges between the points of the collar, soft at the base
        outline.append(pts[i])
    m = cv.fill(outline, CAPE, line=LINE, width=3.0)
    inner = [(-18, top - 8), (-48, top - 22), (-70, top - 70), (-62, top - 70), (-64, top - 92), (-52, top - 78),
             (-38, top - 84), (0, top - 62), (38, top - 82), (54, top - 74), (68, top - 92), (68, top - 66), (76, top - 66),
             (52, top - 20), (20, top - 8)]
    im = cv.mask(inner) & m
    cv.paint(im, LINING)
    cv.shade(im, LINING_SHADE, depth=9, soft=2)
    cv.soft(im, oval(4, top - 40, 56, 34), LINING_SHADE, blur=10, alpha=0.85)
    cv.rim(im, LINING_LIGHT, depth=1.6, alpha=0.5)


def draw_body(cv, p):
    """The tailcoat, open over a red waistcoat, a white jabot and a ruby brooch."""
    top = SHOULDER_Y + drop(p)
    hem = top + 66
    coat = spline([(-30, top - 6), (-40, top + 20), (-42, hem - 10), (-30, hem + 2), (-8, hem + 4), (20, hem + 6),
                   (40, hem), (42, hem - 16), (38, top + 20), (30, top - 6), (0, top - 10)], n=8)
    m = cv.fill(coat, COAT, line=LINE, width=3.2)
    cv.shade(m, COAT_SHADE, depth=11, soft=2)
    cv.rim(m, COAT_LIGHT, depth=2.0, alpha=0.7)
    # The waistcoat, in the opening, with gold buttons.
    vest = spline([(2, top - 4), (22, top - 4), (26, top + 30), (22, hem - 2), (12, hem + 6), (4, hem - 2), (0, top + 30)], n=6)
    vm = cv.fill(vest, VEST, line=LINE, width=2.4)
    cv.shade(vm, VEST_SHADE, depth=5)
    for by in (top + 32, top + 46):
        b = cv.fill(oval(14, by, 2.8, 2.8, n=14), GOLD, line=LINE, width=1.4)
        cv.within(b, oval(13.4, by - 0.8, 1.0, 0.9, n=10), GOLD_LIGHT)
    # Satin lapels.
    for side, pts in ((-1, [(2, top - 6), (-12, top - 4), (-6, top + 24), (2, top + 34)]),
                      (1, [(22, top - 6), (34, top - 2), (28, top + 22), (24, top + 34)])):
        lm = cv.fill(spline(pts, n=4), mix(COAT, COAT_LIGHT, 0.35), line=LINE, width=2.2)
        cv.shade(lm, COAT_SHADE, depth=3)
    # The jabot: white ruffles down from the throat, and the brooch on top.
    for k, (jy, w) in enumerate(((top + 24, 9.0), (top + 14, 11.0), (top + 4, 12.5))):
        # A ruffle: a fan of lace, wider at its scalloped lower edge.
        edge = [(12 - w + 2 * w * i / 6, jy + 6 + (2.6 if i % 2 else 0.0)) for i in range(7)]
        ruffle = spline([(12 - w * 0.45, jy - 7)] + edge + [(12 + w * 0.45, jy - 7)], n=4)
        rm = cv.fill(ruffle, SHIRT, line=LINE, width=1.8)
        cv.shade(rm, SHIRT_SHADE, depth=3)
        for i in (2, 4):
            cv.stroke([(12 - w * 0.2 + w * 0.1 * i - w * 0.3, jy - 4), (12 - w + 2 * w * i / 6, jy + 5)], SHIRT_SHADE, 1.2, alpha=0.9)
    g = cv.fill(oval(12, top - 4, 7.0, 6.2, n=24), GOLD, line=LINE, width=2.0)
    cv.shade(g, GOLD_SHADE, depth=2)
    gm = cv.fill(oval(12, top - 4, 4.4, 3.9, n=20), GEM, line=LINE, width=1.2)
    cv.shade(gm, GEM_SHADE, depth=2)
    cv.within(gm, oval(10.8, top - 5.4, 1.6, 1.2, n=10), GEM_LIGHT)
    cv.soft(m, oval(10, top - 14, 44, 12), COAT_SHADE, blur=6, alpha=0.8)


def draw_head(cv, p):
    hx, hy = HEAD
    hy += drop(p)
    cv.push(rotate=p["tilt"], about=(NECK[0], NECK[1] + drop(p)), move=(0, p["nod"]))
    # The hair at the back, swept back into a point at the nape.
    back = spline([(hx - 50, hy - 54), (hx - 74, hy - 24), (hx - 76, hy + 8), (hx - 62, hy + 30), (hx - 48, hy + 22),
                   (hx - 40, hy - 30)], n=6)
    bm = cv.fill(back, HAIR, line=LINE, width=3.0)
    cv.shade(bm, HAIR_SHADE, depth=6)
    # The face.
    face = spline([(hx - 6, hy - 64), (hx + 42, hy - 54), (hx + 66, hy - 22), (hx + 66, hy + 10),
                   (hx + 54, hy + 34), (hx + 34, hy + 52), (hx + 14, hy + 58), (hx - 10, hy + 54),
                   (hx - 38, hy + 40), (hx - 58, hy + 16), (hx - 66, hy - 16), (hx - 52, hy - 50)], n=8)
    fm = cv.fill(face, SKIN, line=SKIN_LINE, width=3.0)
    cv.shade(fm, SKIN_SHADE, depth=8, soft=3)
    # The pointed ear (his right, on our left).
    ex, ey = hx - 58, hy + 4
    ear = spline([(ex + 8, ey - 10), (ex - 6, ey - 12), (ex - 24, ey - 30), (ex - 12, ey + 2), (ex - 4, ey + 14), (ex + 8, ey + 10)], n=5)
    em = cv.fill(ear, SKIN, line=SKIN_LINE, width=2.6)
    cv.shade(em, SKIN_SHADE, depth=4)
    cv.stroke(spline([(ex + 2, ey - 6), (ex - 10, ey - 14), (ex - 6, ey + 2), (ex, ey + 8)], closed=False, n=4), SKIN_LINE, 1.5, alpha=0.8)
    draw_face(cv, p, hx, hy)
    # The hair on top: slicked back, a widow's peak, a blue sheen, and one loose lock.
    top = spline([(hx - 66, hy - 8), (hx - 74, hy - 44), (hx - 52, hy - 80), (hx - 4, hy - 94), (hx + 42, hy - 84),
                  (hx + 66, hy - 56), (hx + 70, hy - 22), (hx + 62, hy - 30), (hx + 48, hy - 44), (hx + 30, hy - 44),
                  (hx + 18, hy - 22), (hx + 6, hy - 42), (hx - 16, hy - 50), (hx - 40, hy - 40), (hx - 54, hy - 18)], n=7)
    tm = cv.fill(top, HAIR, line=LINE, width=3.0)
    cv.shade(tm, HAIR_SHADE, depth=8, soft=2)
    # Combed-back shine: long arcs running back from the hairline.
    for a, b, c in (((hx - 4, hy - 46), (hx - 30, hy - 66), (hx - 58, hy - 58)), ((hx + 10, hy - 56), (hx - 10, hy - 80), (hx - 44, hy - 80)),
                    ((hx + 36, hy - 56), (hx + 30, hy - 78), (hx + 4, hy - 88))):
        cv.brush(spline([a, b, c], closed=False, n=6), HAIR_SHEEN, 3.6, 0.8, taper=0.25, alpha=0.85)
    # One curl falling free beside the peak.
    curl = spline([(hx + 32, hy - 44), (hx + 41, hy - 32), (hx + 38, hy - 21), (hx + 30, hy - 19)], closed=False, n=6)
    shape = art.ribbon(curl, 6.0, 1.0, 0.05, 0.6)
    cm = cv.mask(shape)
    cv.paint(cm.grown(cv.units(1.3)), LINE)
    cv.paint(cm, HAIR)
    draw_brows(cv, p, hx, hy)
    cv.pop()


def draw_face(cv, p, hx, hy):
    cv.skin = SKIN
    eye_y = hy + 8
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    art.eye(cv, hx - 10, eye_y, 13.5, 17, kinds[0], p["look"], IRIS, IRIS_DARK, LINE, p["lid"], far=False, slant=-4)
    art.eye(cv, hx + 40, eye_y - 1, 10.5, 16, kinds[1], p["look"], IRIS, IRIS_DARK, LINE, p["lid"], far=True, slant=4)
    nx, ny = hx + 22, eye_y + 17
    cv.brush(spline([(nx - 1, ny - 6), (nx + 4, ny + 1), (nx - 1, ny + 3)], closed=False, n=4), SKIN_LINE, 2.0, 1.2, taper=0.3, alpha=0.9)
    art.mouth(cv, hx + 20, eye_y + 32, p["mouth"], 16, SKIN_LINE, fangs=p["fangs"])


def draw_brows(cv, p, hx, hy):
    by = hy + 8 - 24 + 3 * p["frown"]
    tilt = 16 * p["frown"]
    art.brow(cv, hx - 11, by - p["brows"][0] * 6, 22, 10 + p["brows"][0] * 10 + tilt, HAIR, 4.6, far=False, arch=0.16)
    art.brow(cv, hx + 42, by - 2 - p["brows"][1] * 6, 16, 12 + p["brows"][1] * 10 + tilt, HAIR, 4.0, far=True, arch=0.16)


def draw_goblet(cv, x, y, tilt=0.0, full=1.0):
    """A golden goblet of something red, held at its stem."""
    cv.push(rotate=tilt, about=(x, y))
    cv.fill([(x - 7, y + 16), (x + 7, y + 16), (x + 2, y + 12), (x - 2, y + 12)], GOLD, line=LINE, width=1.8)
    cv.stroke([(x, y + 12), (x, y + 2)], LINE, 4.4)
    cv.stroke([(x, y + 12), (x, y + 2)], GOLD, 2.2)
    bowl = spline([(x - 10, y - 16), (x + 10, y - 16), (x + 8, y - 4), (x, y + 2), (x - 8, y - 4)], n=5)
    m = cv.fill(bowl, GOLD, line=LINE, width=2.0)
    cv.shade(m, GOLD_SHADE, depth=3)
    cv.within(m, oval(x - 4, y - 9, 2, 4), GOLD_LIGHT, alpha=0.9)
    cv.fill(oval(x, y - 16, 10, 3, n=24), DRINK if full > 0.1 else GOLD_SHADE, line=LINE, width=1.6)
    cv.pop()


def draw_wrapped(cv, p):
    """The cape wrapped all round him, up to his chin, as he sleeps."""
    top = SHOULDER_Y + drop(p)
    shape = spline([(-34, top - 12), (-56, top + 20), (-66, -6), (-30, 0), (10, 2), (50, -2), (60, -12), (52, top + 20),
                    (36, top - 12), (10, top - 18)], n=8)
    m = cv.fill(shape, CAPE, line=LINE, width=3.2)
    cv.shade(m, CAPE_SHADE, depth=12, soft=2)
    cv.rim(m, CAPE_LIGHT, depth=2.4, alpha=0.8)
    cv.brush(spline([(8, top - 8), (6, top + 30), (10, -6)], closed=False, n=6), LINE, 2.4, 1.2, taper=0.2)
    cv.within(m, [(10, top - 10), (18, top - 10), (16, -4), (12, -4)], LINING, alpha=0.95)
    for fx in (-30, -12, 30):
        cv.brush(spline([(fx, top + 24), (fx - 2, top + 50), (fx + 2, -10)], closed=False, n=5), CAPE_SHADE, 2.6, 0.6, taper=0.3)


def render(pose, density=DENSITY):
    """One frame: Dracula in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    if p["gone"] < 1:
        q = p["squash"]
        flip = -1.0 if p["flip"] else 1.0
        cv.push(move=(p["x"], p["y"]), rotate=p["lean"], scale=(flip * (1 + q * 0.6), 1 - q))
        fs, bs = front_shoulder(p), back_shoulder(p)
        front_t = p["front_hand"] or hand_rest("front", p)
        back_t = p["back_hand"] or hand_rest("back", p)
        if p["wrapped"] < 0.5:
            draw_cape_back(cv, p)
            draw_flap(cv, p, 1, back_t)               # the far half of the cape
            if not p["back_front"]:
                hand_at, _ = draw_arm(cv, bs, back_t, False, p["back_grip"], p["back_elbow"])
                if p["goblet"]:
                    draw_goblet(cv, hand_at[0], hand_at[1] - 4)
            hip_y = HIP_Y + p["crouch"]
            forward = 12.0 if p["seated"] else 0.0
            (fx, fy), (bx, by) = p["feet"]
            if p["seated"]:
                # Sitting, the cape lies behind him and his legs stretch out in front of it.
                draw_flap(cv, p, -1, front_t)
            draw_leg(cv, (10 + forward, hip_y), (bx, by), near=False)
            draw_leg(cv, (-12 + forward, hip_y), (fx, fy), near=True)
            draw_body(cv, p)
            if not p["seated"]:
                draw_flap(cv, p, -1, front_t)         # the near half, over his side
        else:
            hip_y = HIP_Y + p["crouch"]
            (fx, fy), (bx, by) = p["feet"]
            draw_leg(cv, (22, hip_y), (bx, by), near=False)
            draw_leg(cv, (0, hip_y), (fx, fy), near=True)
            draw_wrapped(cv, p)
        draw_collar(cv, p)
        if p["bat_hangs"]:
            hx_, hy_ = hang_point(p)
            pet_bat(cv, hx_, hy_, 0.0, asleep=p["bat_hangs"] == "asleep", upside_down=True)
        draw_head(cv, p)
        if p["wrapped"] < 0.5:
            if p["back_front"]:
                hand_at, _ = draw_arm(cv, bs, back_t, True, p["back_grip"], p["back_elbow"])
                if p["goblet"]:
                    draw_goblet(cv, hand_at[0], hand_at[1] - 4, tilt=-40 * p["sip"])
            draw_arm(cv, fs, front_t, True, p["front_grip"], p["front_elbow"])
        cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- things in the scene
def pet_bat(cv, x, y, flap, asleep=False, upside_down=False, facing=1, size=15.0):
    art.bat(cv, x, y, size, flap, BAT, BAT_WING, BAT_INNER, LINE, eyes=(255, 214, 90), facing=facing,
            asleep=asleep, upside_down=upside_down)


def big_bat(cv, x, y, flap, facing=1):
    """Dracula as a bat: larger, with a tiny tall collar and his red eyes."""
    art.bat(cv, x, y, 40.0, flap, (44, 36, 58), (52, 44, 70), (190, 40, 70), LINE, eyes=(255, 60, 90), facing=facing)


def smoke(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, SMOKE, SMOKE_LINE, alpha, seed=seed, shade=SMOKE_SHADE)


def moon(cv, x, y, r, alpha):
    """A crescent moon, with a soft glow."""
    disc = cv.mask(oval(x, y, r, r, n=48))
    cv.paint(cv.mask(oval(x, y, r * 1.4, r * 1.4, n=48)).blurred(cv.units(r * 0.3)), MOON, 0.35 * alpha)
    crescent = disc - cv.mask(oval(x + r * 0.45, y - r * 0.2, r * 0.9, r * 0.9, n=48))
    cv.paint(crescent.grown(cv.units(1.6)), (150, 128, 80), alpha)
    cv.paint(crescent, MOON, alpha)
    cv.shade(crescent, MOON_SHADE, depth=r * 0.25, alpha=alpha)


# ---------------------------------------------------------------- what Dracula does
REST_F = (-34.0, -63.0)
REST_B = (34.0, -66.0)
SEAT = dict(seated=True, crouch=30.0, feet=((36.0, 0.0), (50.0, -2.0)))
COLLAR_TIP = (86.0, -174.0)               # where the bat hangs from, standing


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def flapping(t, period=0.22):
    return math.sin(2 * math.pi * t / period)


def walk_feet(t, period=0.5, stride=34.0, lift=8.0):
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


def bat_lap(t, start, length):
    """The bat dropping off his collar, flying once round his head, and hanging up again:
    (x, y, behind him?, facing) at time t, or None while it hangs."""
    u = (t - start) / length
    if u <= 0 or u >= 1:
        return None
    phi = 2 * math.pi * smooth(u, 0.0, 1.0)
    cx, cy = 0.0, -214.0
    x = cx + 104 * math.cos(phi)
    y = cy - 46 * math.sin(phi) + 12 * math.sin(3 * phi)
    # Out from the collar point and back to it.
    leave, back = smooth(u, 0.0, 0.12), smooth(u, 0.88, 1.0)
    w = min(leave, 1 - back)
    x = lerp(COLLAR_TIP[0], x, w)
    y = lerp(COLLAR_TIP[1] + 14, y, w)
    behind = math.sin(phi) > 0.15
    facing = -1 if math.sin(phi) > 0 else 1
    return x, y, behind, facing


def idle(t):
    """Standing about, his cape stirring. Blinks; his bat wakes, flies once round his head and
    hangs up again, and he watches it; a smile that shows his fangs, with a glint; a sweep of
    the cape."""
    p = dict(eyes=blink(t, (1.2, 7.0)) or "open", mouth="smirk", flutter=2.0 * wave(t, 2.0), cape=1.5 * wave(t, 4.0))
    lap = bat_lap(t, 2.4, 4.0)
    if lap is not None:
        x, y, behind, facing = lap
        item = (lambda cv, x=x, y=y, f=facing: pet_bat(cv, x, y, flapping(t), facing=f))
        (p.setdefault("_back", []) if behind else p.setdefault("_front", [])).append(item)
        p["bat_hangs"] = None
        p["look"] = (max(-1.0, min(1.0, x / 90)), -0.6)
        p["tilt"] = 4 * max(-1.0, min(1.0, x / 100))
    else:
        p["bat_hangs"] = "asleep" if t < 2.0 else "awake"
    grin = bump(t, 4.6, 0.2, 0.9, 0.2)
    if grin > 0.5:
        p["mouth"] = "smile"
        p["eyes"] = "half"
        p.setdefault("_front", []).append(lambda cv, g=grin: art.sparkle(cv, 34, -138, 7 * g + 1, (255, 255, 255), LINE, g,
                                                                          rot=30 * t))
    sweep = bump(t, 6.1, 0.35, 0.3, 0.45)
    if sweep > 0:
        p.update(hold=(sweep, 0.0), front_hand=(lerp(REST_F[0], -66, sweep), lerp(REST_F[1], -96, sweep)), front_elbow=-1)
    p["front"] = tuple(p.pop("_front", []))
    p["back"] = tuple(p.pop("_back", []))
    return p


def walk(t, period=0.5):
    """A gliding walk, holding his cape out a little, the cape sweeping behind him."""
    w = 2 * math.pi * t / period
    return dict(feet=walk_feet(t, period), crouch=2.0, y=-2.5 * math.sin(w) ** 2, lean=4.0,
                hold=(0.35, 0.0), front_hand=(-52.0, -84.0 + 3 * math.sin(w)), front_elbow=-1,
                back_hand=(REST_B[0] + 7 * math.cos(w), REST_B[1]), cape=-9 + 2 * math.sin(2 * w),
                flutter=4 * math.sin(2 * w), bat_hangs="asleep")


def sitting(t):
    """Sat down, legs out, sipping from a goblet; a contented sigh."""
    sip = bump(t, 2.0, 0.5, 0.9, 0.5)
    p = dict(SEAT, goblet=True, back_front=True, sip=sip, back_grip="hold",
             back_hand=(lerp(30.0, 20.0, sip), lerp(-60.0, -92.0, sip)),
             eyes=("closed" if sip > 0.6 else blink(t, (0.8, 5.2)) or "open"), mouth="o" if sip > 0.6 else "smile",
             front_hand=(-30.0, -38.0), tilt=-6 * sip, bat_hangs="asleep", flutter=1.5 * wave(t, 3.0))
    if 3.4 < t < 4.4:
        p.update(eyes="happy", mouth="smile")
    return p


def asleep(t):
    """Asleep where he sits, wrapped in his cape; his bat asleep upside down from his collar."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    return dict(SEAT, wrapped=1.0, eyes="closed", mouth="smile", nod=2 + 3 * breath, tilt=6.0, bat_hangs="asleep")


def dance(t):
    """The clip shown during every built-in dance move: the cape flung wide on the beat and
    drawn in again, a hop between the beats."""
    w = 2 * math.pi * t
    hop = math.sin(w) ** 2
    open_ = 0.5 + 0.5 * math.cos(2 * w)
    return dict(y=-11 * hop, squash=0.05 * (1 - hop) ** 6 - 0.03 * hop, lean=4 * math.sin(w), tilt=-4 * math.sin(w),
                eyes="happy", mouth="open", hold=(open_, open_),
                front_hand=(lerp(-40, -74, open_), lerp(-80, -126, open_)), back_hand=(lerp(40, 76, open_), lerp(-84, -124, open_)),
                front_elbow=-1, back_elbow=-1, back_front=True, flutter=3 * math.sin(2 * w),
                feet=((-14, -5 * max(0.0, math.sin(w))), (14, -5 * max(0.0, -math.sin(w)))), bat_hangs="awake")


def bat_swarm(t):
    """Bat Swarm, eight beats: he lifts his cape, vanishes in a puff of smoke, and a swarm of
    bats circles where he stood; they gather, another puff, and he is back, cape wide."""
    p = dict(mouth="smile", bat_hangs="awake")
    front, back = [], []
    if t < 0.6:
        u = smooth(t, 0.0, 0.5)
        p.update(hold=(u, u), front_hand=(lerp(REST_F[0], -66, u), lerp(REST_F[1], -128, u)),
                 back_hand=(lerp(REST_B[0], 70, u), lerp(REST_B[1], -126, u)), front_elbow=-1, back_elbow=-1, back_front=u > 0.5,
                 eyes="half", brows=(0.6, 0.6), crouch=6 * u)
    elif t < 3.3:
        p.update(gone=1.0, bat_hangs=None)
    else:
        u = smooth(t, 3.3, 3.6)
        settle = smooth(t, 3.6, 4.0)
        p.update(hold=(1 - settle, 1 - settle), front_hand=(lerp(-70, REST_F[0], settle), lerp(-124, REST_F[1], settle)),
                 back_hand=(lerp(72, REST_B[0], settle), lerp(-122, REST_B[1], settle)), front_elbow=-1, back_elbow=-1,
                 back_front=settle < 0.5, eyes="happy" if t < 3.8 else "open", mouth="open" if t < 3.8 else "smirk",
                 squash=0.08 * bump(t, 3.3, 0.04, 0.0, 0.16), bat_hangs=None if t < 3.7 else "awake")
    # The puffs.
    for at in (0.48, 3.15):
        age = t - at
        if 0 <= age < 0.5:
            r = 50 + 46 * smooth(age, 0.0, 0.15)
            front.append(lambda cv, r=r, a=1 - smooth(age, 0.3, 0.5), at=at: smoke(cv, 0, -128, r, a, seed=int(at * 10)))
    # The swarm.
    if 0.6 <= t < 3.45:
        u = (t - 0.6) / 2.85
        gather = smooth(t, 2.9, 3.3)
        spread = smooth(t, 0.6, 0.95)
        for i in range(8):
            phi = 2 * math.pi * (i / 8 + 0.55 * u * (1 if i % 2 else -1) * 2)
            rx, ry = (70 + 40 * rnd(i)) * spread * (1 - gather), (40 + 20 * rnd(i, 1)) * spread * (1 - gather)
            x, y = rx * math.cos(phi), -150 + ry * math.sin(phi) - 30 * rnd(i, 2)
            behind = math.sin(phi) < -0.2
            item = (lambda cv, x=x, y=y, i=i, f=(1 if math.cos(phi + 1.57) > 0 else -1):
                    pet_bat(cv, x, y, flapping(t + i * 0.05, 0.18), facing=f, size=12 + 4 * rnd(i, 3)))
            (back if behind else front).append(item)
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


# ---- Night Flight: off into the night as a bat, under the moon
FLIGHT = [(0, -150), (-120, -250), (-70, -380), (90, -400), (170, -280), (60, -210), (-130, -300), (-40, -420),
          (110, -340), (40, -230), (0, -150)]


def flight_path(u):
    """Where the bat is along the flight, u from 0 to 1."""
    pts = spline(FLIGHT, closed=False, n=16)
    i = min(len(pts) - 2, max(0, u * (len(pts) - 1)))
    k = int(i)
    f = i - k
    (x0, y0), (x1, y1) = pts[k], pts[k + 1]
    return lerp(x0, x1, f), lerp(y0, y1, f), (1 if x1 >= x0 else -1)


def night_flight(t):
    """Night Flight, about ten seconds: he spreads his cape and turns into a bat in a puff of
    smoke, flies loops under a crescent moon with his little bat close behind, swoops back
    down, and lands as himself with a bow."""
    p = dict(mouth="smirk", bat_hangs="awake")
    front, back = [], []
    sky = smooth(t, 1.0, 1.6) * (1 - smooth(t, 7.6, 8.2))
    if sky > 0:
        back.append(lambda cv, a=sky: moon(cv, -150, -380, 34, a))
    if t < 0.75:
        u = smooth(t, 0.0, 0.6)
        p.update(hold=(u, u), front_hand=(lerp(REST_F[0], -70, u), lerp(REST_F[1], -124, u)), back_hand=(lerp(REST_B[0], 74, u), lerp(REST_B[1], -122, u)),
                 front_elbow=-1, back_elbow=-1, back_front=u > 0.5, eyes="closed" if u > 0.6 else "half", crouch=8 * u)
    elif t < 8.15:
        p.update(gone=1.0, bat_hangs=None)
        u = ramp(t, 0.85, 8.0)
        x, y, facing = flight_path(smooth(u, 0.0, 1.0))
        flap = flapping(t, 0.3)
        front.append(lambda cv, x=x, y=y, f=facing, fl=flap: big_bat(cv, x, y, fl, f))
        # A trail of little stars.
        for k in range(1, 6):
            uu = max(0.0, u - k * 0.012)
            sx, sy, _ = flight_path(smooth(uu, 0.0, 1.0))
            back.append(lambda cv, sx=sx, sy=sy, k=k: art.sparkle(cv, sx, sy + 4, 6 - k * 0.8, (236, 214, 255), None, 0.8 - 0.14 * k))
        # His little bat, a moment behind.
        lx, ly, lf = flight_path(smooth(max(0.0, u - 0.05), 0.0, 1.0))
        front.append(lambda cv, lx=lx, ly=ly, lf=lf: pet_bat(cv, lx - 20 * lf, ly + 16, flapping(t, 0.18), facing=lf, size=12))
    else:
        land = bump(t, 8.15, 0.04, 0.0, 0.2)
        bow = bump(t, 8.45, 0.35, 0.55, 0.45)
        settle = smooth(t, 9.3, 9.9)
        p.update(hold=(0.0, lerp(1.0, 0.0, settle)), squash=0.1 * land, lean=12 * bow, nod=4 * bow,
                 front_hand=(lerp(REST_F[0], 6, bow), lerp(REST_F[1], -100, bow)), front_elbow=1,
                 back_hand=(lerp(74, REST_B[0], settle), lerp(-110, REST_B[1], settle)), back_elbow=-1, back_front=settle < 0.5,
                 eyes="closed" if bow > 0.4 else "half", mouth="smirk", bat_hangs="awake" if t > 9.5 else None)
        if t < 9.5:
            u = smooth(t, 8.2, 9.5)
            bx, by = lerp(-60, COLLAR_TIP[0], u), lerp(-260, COLLAR_TIP[1] + 14, u) - 40 * math.sin(math.pi * u)
            front.append(lambda cv, bx=bx, by=by: pet_bat(cv, bx, by, flapping(t, 0.18), facing=1))
    for at in (0.6, 7.98):
        age = t - at
        if 0 <= age < 0.5:
            r = 50 + 46 * smooth(age, 0.0, 0.15)
            front.append(lambda cv, r=r, a=1 - smooth(age, 0.3, 0.5), at=at: smoke(cv, 0, -128, r, a, seed=int(at * 10)))
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


def carried(t):
    """Picked up: arms folded, not amused, legs swinging, cape hanging."""
    w = 2 * math.pi * t / 0.4
    return dict(eyes="half", mouth="frown", frown=1.0, front_hand=(14.0, -94.0), back_hand=(-6.0, -96.0), back_front=True,
                front_elbow=1, back_elbow=1, lean=3 * math.sin(w),
                feet=((-10 + 5 * math.sin(w), -10 - 5 * max(0, math.sin(w))), (14 - 5 * math.sin(w), -10 - 5 * max(0, -math.sin(w)))),
                flutter=4 * math.sin(2 * w), cape=3 * math.sin(w), bat_hangs="awake")


def falling(t):
    """Dropping through the air, his cape spread wide like wings."""
    w = 2 * math.pi * t / 0.24
    return dict(eyes="wide", mouth="o", hold=(1.0, 1.0), front_hand=(-72, -124 + 3 * math.sin(w)), back_hand=(76, -122 - 3 * math.sin(w)),
                front_elbow=-1, back_elbow=-1, back_front=True, feet=((-14, -8), (16, -4)), flutter=5 * math.sin(w), bat_hangs="awake")


def prepare(poses, fps, loops):
    """Follow-through: the cape trails behind his movements and settles after them."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    for p, a, b in zip(poses, vx, vy):
        p["_vx"], p["_vy"] = a, b
    springs = {
        "cape": (lambda p, i: p.get("cape", 0.0) - 0.05 * p["_vx"] + 0.03 * p["_vy"], 2.2, 0.35),
        "flutter": (lambda p, i: p.get("flutter", 0.0), 3.0, 0.4),
    }
    return art.follow(poses, fps, loops, springs)


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 15, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 6.0, 15, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Cape Swish", dance, 1.0, 20, 1.0),
    "dance_bat_swarm": ("Bat Swarm", bat_swarm, 4.0, 20, 1.0),
    "dance_night_flight": ("Night Flight", night_flight, 10.0, 15, 0.6),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
}


SHOWCASE = [
    # The picture in the README (docs/dracula.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Walking", "walk", 0.12, None),
    ("Cape Swish (every dance move)", "dance", 0.5, (200, 50, 70)),
    ("Bat Swarm", "dance_bat_swarm", 0.45, (130, 80, 200)),
    ("Night Flight", "dance_night_flight", 2.76, False),          # he is a bat, up by the moon
    ("Napping", "sleep", 2.0, None),
]


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "dracula.png", SHOWCASE, CLIPS, render, VIEW, {"bat_hangs": None},
                     prepare=prepare)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Dracula", CLIPS, render, VIEW, DENSITY, {"bat_hangs": None}, 158, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
