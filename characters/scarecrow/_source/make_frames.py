#!/usr/bin/env python3
"""Draws Scarecrow, the friendly scarecrow, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/scarecrow.png, the picture in the README
    python3 make_frames.py --preview OUT   # draws a few poses side by side into OUT (a .png)
    python3 make_frames.py --preview OUT walk          # eight moments of a clip
    python3 make_frames.py --preview OUT sit 2.0 3.2   # the moments named, in seconds
        (add --big for twice the size, --small for the size he is on a desktop, on a light
        and a dark background)

Scarecrow's look follows an AI-generated reference picture supplied by the project's author. The picture
itself is not used: no pixel of it is in these frames and it is not in the repository. Every
frame is drawn from shapes by this script, with the drawing tools in tools/chibi_art.py.

He is a chibi scarecrow: a big round burlap sack for a head, with seams sewn down its sides
in thick thread, two brown buttons for eyes with crossed thread, an orange patch of a nose
and a long stitched smile with a little open mouth; a huge battered straw hat, worn at a
tilt, with a frayed brim of loose straw, a blue patch, a green band, a sunflower, and a
small black crow perched on the brim; a ragged straw collar tied with rope; an orange plaid
flannel shirt with blue patches, straw at the cuffs and cloth mittens; a rope belt; blue
jeans with a patch on one knee and straw at the ankles; and chunky brown boots. He stands
with a hand on his hip.

Each clip is a function of time that returns a pose; render() draws a pose. The hat and its
brim, the straw, the rope's ends and the bow at his neck follow his movements on springs.
In the two fishing clips (fish_hold and fish_reel) both his mittens are put on the rod's grip
in every frame, however the rest of him moves (hands_on()): the app draws the rod from there,
and the line, the float, the pond and the catch. The grips are FISH_GRIP and REEL_GRIP.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import chibi_art as art                                         # noqa: E402
from chibi_art import bend, bump, lerp, mix, oval, ramp, rnd, shifted, smooth, spline, wave  # noqa: E402

# ---------------------------------------------------------------- colours
LINE = (72, 40, 28)                       # the outline: a dark warm brown
THREAD = (236, 208, 160)                  # the thick thread he is sewn with
BURLAP, BURLAP_SHADE, BURLAP_DEEP, BURLAP_LIGHT = (228, 200, 152), (198, 162, 116), (162, 122, 84), (246, 226, 186)
WEAVE = (156, 118, 78)
COLLAR, COLLAR_SHADE = (238, 212, 162), (206, 172, 122)
STRAW, STRAW_DARK, STRAW_LIGHT, STRAW_LINE = (246, 214, 124), (222, 176, 88), (255, 238, 172), (130, 82, 38)
HAT, HAT_SHADE, HAT_DEEP, HAT_LIGHT, HAT_ROW = (238, 204, 132), (208, 166, 98), (182, 134, 76), (253, 232, 174), (186, 142, 80)
BAND, BAND_SHADE, BAND_LIGHT = (62, 136, 104), (40, 100, 80), (114, 180, 138)
PLAID, PLAID_SHADE, PLAID_LIGHT = (234, 118, 60), (198, 82, 46), (252, 162, 102)
PLAID_DARK, PLAID_THIN = (176, 58, 40), (255, 222, 170)
DENIM, DENIM_SHADE, DENIM_LIGHT, DENIM_DARK = (94, 140, 202), (64, 102, 168), (144, 182, 232), (44, 70, 126)
PATCH, PATCH_SHADE, PATCH_LIGHT = (102, 142, 194), (72, 106, 162), (152, 186, 224)
ROPE, ROPE_SHADE, ROPE_LIGHT = (226, 192, 138), (176, 134, 86), (248, 224, 178)
BOOT, BOOT_SHADE, BOOT_LIGHT, SOLE = (148, 100, 66), (108, 68, 46), (194, 146, 104), (84, 52, 38)
BUTTON, BUTTON_SHADE, BUTTON_LIGHT = (160, 116, 82), (112, 76, 54), (208, 166, 126)
SHIRT_BUTTON = (248, 228, 184)
NOSE, NOSE_SHADE, NOSE_LIGHT = (247, 126, 40), (212, 90, 28), (255, 180, 100)
MOUTH, TONGUE = (92, 40, 34), (200, 96, 80)
BLUSH = (238, 150, 110)
CROW, CROW_SHADE, CROW_SHEEN, CROW_BELLY = (60, 62, 82), (38, 38, 56), (120, 128, 176), (82, 86, 110)
BEAK, BEAK_SHADE, CROW_FOOT = (244, 160, 62), (206, 112, 40), (150, 132, 122)
PETAL, PETAL_SHADE, SEEDS, SEEDS_LIGHT = (253, 204, 58), (232, 150, 30), (112, 68, 38), (168, 110, 62)
LEAF, LEAF_SHADE, LEAF_LIGHT = (104, 172, 84), (60, 124, 66), (160, 210, 120)
PUMPKIN, PUMPKIN_SHADE, PUMPKIN_LIGHT, PUMPKIN_STEM = (244, 136, 50), (206, 96, 34), (255, 186, 104), (104, 128, 60)
GLOW, GLOW_HOT = (255, 214, 96), (255, 246, 196)
BALE, BALE_SHADE, BALE_LIGHT, BALE_TWINE = (240, 200, 104), (206, 154, 64), (255, 230, 156), (150, 92, 56)
MOON, MOON_SHADE, MOON_GLOW = (255, 204, 120), (240, 162, 84), (255, 196, 120)
AUTUMN = ((236, 112, 44), (214, 64, 44), (246, 186, 60), (190, 86, 40))
HEART, DUST = (240, 96, 112), (226, 206, 170)

# ---------------------------------------------------------------- the figure (units)
# Feet at (0, 0), y downwards. Standing, he is about 300 units tall from his soles to the top
# of his hat, and more than half of that is his head and hat.
HIP_Y = -61.0
THIGH, SHIN = 17.5, 17.0
ANKLE = 27.0                              # how far above the sole a trouser leg ends
BELT_Y = -74.0
SHOULDER_Y = -118.0
UPPER, FORE = 30.0, 26.0
REACH = UPPER + FORE
NECK = (3.0, -139.0)
HEAD = (3.0, -186.0)                      # the middle of the sack
HEAD_COCK = -3.0                          # he holds his head a little on one side
BRIM = (1.0, -47.0)                       # the middle of the hat's brim, from the middle of the head
HAT_COCK = -7.0                           # and wears his hat at more of a tilt
BRIM_RX, BRIM_RY = 108.0, 18.0
SAG_LEFT, SAG_RIGHT = 24.0, 3.0           # how far the ends of the brim hang
CROWN_LEAN = -6.0                         # the top of the crown leans this far over
CROWN = 0.84                              # how tall the crown is (1: 79 units)
CROW_HOME, CROW_TOP = (72.0, -3.0), (-4.0, -67.0)   # his crow's place on the brim, and the top of the crown (on the hat)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,            # the whole figure
    crouch=0.0,                                     # how far the hips drop
    flip=False,                                     # facing left instead
    spin=0.0,                                       # turned this many degrees round (he is flat, so he narrows and flips)
    tilt=0.0, nod=0.0,                              # the head
    eyes="open", look=(0.0, 0.0), mouth="smile",    # (mouth: a name, or (name, how far open))
    front_hand=None, back_hand=None,                # where the wrists are (None: one hand on his hip, the other by his side)
    front_grip="round", back_grip="round",
    front_elbow=1, back_elbow=-1,                   # which way the elbows point (on a hanging arm 1 is left, -1 right; between: a softer bend)
    back_front=True,                                # his left arm in front of his body
    arms_behind=False,                              # both arms behind his head and hat (whirling)
    feet=((-17.0, 0.0), (19.0, 0.0)),               # front foot (his right), back foot
    toes=(-1, 1),                                   # which way each boot points (splayed, standing; (1, 1) walking)
    hat_off=0.0,                                    # the hat pulled down over his eyes (asleep)
    hat_lift=0.0,                                   # the hat lifted off his head
    hat_tip=0.0,                                    # the hat tipped forward in a bow (0 to 1; less than 0 tips it back)
    brim=0.0, straw=0.0, rope=0.0, twine=0.0,       # springy parts (set by the springs)
    crow=1.0,                                       # where his crow is on the hat (1 its place on the brim .. 0 the top), or None
    crow_kind="sit", crow_face=1, crow_hop=0.0, crow_flap=0.0, crow_look=0.0,
    held=None,                                      # draw(cv): something held in front of him
    front=(), back=(),                              # things in front of and behind him
    hold=False,                                     # this frame is the same as the one before it (see prepare())
)

VIEW = (-260.0, -470.0, 520.0, 490.0)               # left, top, width, height of the scene, in units
DENSITY = 1.0                                       # saved pixels per unit


def drop(p):
    """How far the upper body is lowered by a crouch."""
    return p["crouch"] * 0.85


def front_shoulder(p):
    return (-35.0, SHOULDER_Y + drop(p))


def back_shoulder(p):
    return (36.0, SHOULDER_Y - 1 + drop(p))


def hand_rest(side, p):
    """Where a wrist is when it is not doing anything: one hand on his hip, the other by his side."""
    sx, sy = front_shoulder(p) if side == "front" else back_shoulder(p)
    return (sx, sy + 40) if side == "front" else (sx + 6, sy + 49.5)


# ---------------------------------------------------------------- weave, stitches, patches and straw
def hatch(cv, mask, colour, spacing, width, angle=0.0, alpha=0.25, origin=(0.0, 0.0)):
    """Parallel lines across the mask (a weave, a check, the twist of a rope). Unlike
    Canvas.pattern they are fixed to the part: they start from `origin` and are placed as
    things are now, so they turn with a tilted head and stay put on a swinging arm.
    `angle` 0 gives upright lines."""
    if mask.empty:
        return
    h, w = mask.a.shape
    ux, uy, _ = np.linalg.inv(cv.m) @ np.array([(mask.x0 + w / 2) / cv.k + cv.left, (mask.y0 + h / 2) / cv.k + cv.top, 1.0])
    stretch = float(min(np.linalg.svd(cv.m[:2, :2], compute_uv=False)))
    reach = math.hypot(w, h) / 2 / cv.k / max(stretch, 0.05) + spacing
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    across = (ux - origin[0]) * c + (uy - origin[1]) * s          # the middle of the mask, measured from the origin
    along = -(ux - origin[0]) * s + (uy - origin[1]) * c
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    thick = max(1, round(cv.units(width)))
    for k in range(math.floor((across - reach) / spacing), math.ceil((across + reach) / spacing) + 1):
        bx, by = origin[0] + c * k * spacing, origin[1] + s * k * spacing
        (x0, y0), (x1, y1) = cv.px([(bx - s * (along - reach), by + c * (along - reach)),
                                    (bx - s * (along + reach), by + c * (along + reach))])
        d.line((x0 - mask.x0, y0 - mask.y0, x1 - mask.x0, y1 - mask.y0), fill=255, width=thick)
    cv.paint(art.Mask(np.array(img), mask.x0, mask.y0) & mask, colour, alpha)


def weave(cv, mask, origin, angle=0.0, spacing=4.6, alpha=0.16, colour=WEAVE):
    """The weave of burlap: fine threads both ways."""
    hatch(cv, mask, colour, spacing, 0.8, angle, alpha, origin)
    hatch(cv, mask, colour, spacing, 0.8, angle + 90, alpha, origin)


def plaid(cv, mask, origin, angle=0.0, spacing=13.0):
    """The flannel's check: broad darker bands both ways (darker still where they cross), and
    a thin pale line between them."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    half = (origin[0] + spacing / 2 * (c - s), origin[1] + spacing / 2 * (s + c))
    for a in (angle, angle + 90):
        hatch(cv, mask, PLAID_DARK, spacing, spacing * 0.30, a, 0.34, origin)
    for a in (angle, angle + 90):
        hatch(cv, mask, PLAID_THIN, spacing, 1.0, a, 0.55, half)


def along(points, spacing, offset=0.5):
    """Points every `spacing` units along a line, with the direction of the line there."""
    out = []
    pts = [tuple(p) for p in points]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    if total <= 0:
        return out
    count = max(1, int(total / spacing))
    step = total / count
    s, k, walked = step * offset, 0, 0.0
    while s < total and k < len(seg):
        while k < len(seg) and walked + seg[k] < s:
            walked += seg[k]
            k += 1
        if k >= len(seg):
            break
        u = (s - walked) / max(seg[k], 1e-6)
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        d = max(seg[k], 1e-6)
        out.append(((lerp(ax, bx, u), lerp(ay, by, u)), ((bx - ax) / d, (by - ay) / d)))
        s += step
    return out


def stitch(cv, x, y, ux, uy, length, width, colour, line=None, within=None):
    """One stitch: a short thread centred on (x, y) and lying along (ux, uy). With `line` it is
    a thick thread with an outline of its own."""
    h = length / 2
    seg = [(x - ux * h, y - uy * h), (x + ux * h, y + uy * h)]
    for w, c in ((width + 2.2, line), (width, colour)):
        if c is not None:
            m = cv.line_mask(seg, w)
            cv.paint(m & within if within is not None else m, c)


def stitches(cv, points, colour, spacing=7.0, length=4.0, width=1.5, kind="dash", line=None, skip=None):
    """Stitches along a line: dashes along it (a running stitch) or ticks across it. `skip`
    (x0, x1) leaves a gap."""
    for (x, y), (ux, uy) in along(points, spacing):
        if skip is not None and skip[0] < x < skip[1]:
            continue
        if kind == "dash":
            stitch(cv, x, y, ux, uy, length, width, colour, line)
        else:
            stitch(cv, x, y, -uy, ux, length, width, colour, line)


def patch(cv, corners, within=None, thread=LINE, colour=PATCH, shade=PATCH_SHADE, width=2.2):
    """A square of blue cloth sewn on: its twill, its shadow, an outline, and stitches over
    its edge."""
    pts = spline(corners, n=3)
    m = cv.mask(pts)
    if within is not None:
        m = m & within
    cv.paint(m, colour)
    (ax, ay), (bx, by) = corners[0], corners[1]
    hatch(cv, m, PATCH_LIGHT, 3.4, 0.8, math.degrees(math.atan2(by - ay, bx - ax)) + 45, 0.35, corners[0])
    cv.shade(m, shade, depth=3.5)
    edge = cv.line_mask(pts, width, closed=True)
    cv.paint(edge & within if within is not None else edge, LINE)
    n = len(corners)
    for i in range(n):                             # two stitches over each side
        (ax, ay), (bx, by) = corners[i], corners[(i + 1) % n]
        d = math.hypot(bx - ax, by - ay) or 1.0
        ux, uy = (bx - ax) / d, (by - ay) / d
        for u in ((0.3, 0.72) if d > 13 else (0.5,)):
            x, y = lerp(ax, bx, u), lerp(ay, by, u)
            stitch(cv, x, y, -uy, ux, 5.6, 1.5, thread, None, within)
    return m


def straw(cv, x, y, angle, length, width=3.4, curl=0.0, tone=0, line_width=1.4):
    """One stalk of straw from (x, y), pointing along `angle`, a little curved by `curl`."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    pts = [(x + ux * length * u + nx * curl * length * u * u, y + uy * length * u + ny * curl * length * u * u)
           for u in (0.0, 0.35, 0.7, 1.0)]
    pts = spline(pts, closed=False, n=4)
    colour = (STRAW, STRAW_DARK, STRAW_LIGHT)[tone % 3]
    outer = art.ribbon(pts, width + 2 * line_width, 1.2 + 2 * line_width * 0.6, 0.0, 0.25)
    inner = art.ribbon(pts, width, 1.0, 0.0, 0.25)
    cv.paint(cv.mask(outer), STRAW_LINE)
    cv.paint(cv.mask(inner), colour)


def tuft(cv, x, y, angle, spread, length, count, seed=0, sway=0.0, width=3.4):
    """A bunch of straw poking out, fanned round `angle` over `spread` degrees. `sway` (a spring)
    bends the stalks."""
    for i in range(count):
        u = (i + 0.5) / count - 0.5
        a = angle + spread * u + 10 * (rnd(seed, i) - 0.5)
        ln = length * (0.62 + 0.38 * rnd(seed, i + 7))
        bx, by = x + 3 * u * math.cos(math.radians(angle + 90)), y + 3 * u * math.sin(math.radians(angle + 90))
        straw(cv, bx, by, a + sway * (0.6 + 0.4 * rnd(seed, i + 3)), ln, width * (0.8 + 0.3 * rnd(seed, i + 5)),
              curl=0.12 * (rnd(seed, i + 11) - 0.5) + 0.004 * sway, tone=int(rnd(seed, i + 13) * 3))


def chaff(cv, x, y, angle, length=11.0, alpha=1.0):
    """A loose bit of straw, drifting."""
    a = math.radians(angle)
    ux, uy = math.cos(a) * length / 2, math.sin(a) * length / 2
    pts = [(x - ux, y - uy), (x + ux, y + uy)]
    cv.paint(cv.line_mask(pts, 3.6 + 2.6), STRAW_LINE, alpha)
    cv.paint(cv.line_mask(pts, 3.6), STRAW, alpha)


def rope_line(cv, pts, width, origin=None):
    """A length of rope: its outline, and the twist of its strands."""
    cv.paint(cv.line_mask(pts, width + 2.8), LINE)
    m = cv.line_mask(pts, width)
    cv.paint(m, ROPE)
    hatch(cv, m, ROPE_SHADE, 4.4, 1.3, 58, 0.9, origin or pts[0])
    return m


# ---------------------------------------------------------------- drawing the parts
def draw_boot(cv, fx, fy, toe, near, pitch=0.0):
    """A chunky old boot with its sole at (fx, fy): a round toe, a welt, and rope wound round
    the ankle and laced over the instep. `toe` is the way it points (1 right, -1 left)."""
    cv.push(move=(fx, fy), rotate=pitch, about=(0.0, -ANKLE), scale=(toe, 1.0))
    shape = spline([(-13.5, -28.5), (12.5, -28.5), (13.5, -18), (19, -17.5), (25, -12.5), (27, -5), (25, 0.8), (-12, 0.8),
                    (-14.5, -4), (-13.5, -14)], n=5)
    colour = BOOT if near else mix(BOOT, BOOT_SHADE, 0.3)
    m = cv.fill(shape, colour, line=LINE, width=3.0)
    cv.shade(m, BOOT_SHADE, depth=5.5)
    cv.within(m, oval(18.5, -12.5, 5.8, 3.4, -10 * toe), BOOT_LIGHT, alpha=0.85)        # the shine on the toe
    cv.within(m, [(-14, -28.5), (13, -28.5), (13, -25), (-14, -25)], BOOT_LIGHT, alpha=0.45)
    cv.within(m, [(-16, -4.2), (31, -4.2), (31, 3), (-16, 3)], SOLE)
    cv.paint(cv.line_mask([(-14, -4.9), (29, -4.9)], 1.6) & m, BOOT_LIGHT, 0.9)       # the welt
    for y in (-20.0, -15.5):                       # rope round the ankle
        seg = [(-13.5, y), (12.5, y + 0.6)]
        cv.paint(cv.line_mask(seg, 4.6) & m.grown(cv.units(1.0)), LINE)
        cv.paint(cv.line_mask(seg, 2.3), ROPE)
    for a, b in (((6, -16.5), (16.5, -10)), ((7, -10), (15.5, -16.5))):                   # and laced across
        cv.stroke([a, b], LINE, 3.8)
        cv.stroke([a, b], ROPE, 1.7)
    cv.pop()


def draw_leg(cv, hip, foot, p, near, toe, sway=0.0):
    """A boot, a short wide leg in jeans, and a ruff of straw poking out of the bottom of the
    trousers. The knee bends the way the boot points."""
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - ANKLE), outward=-toe)
    ux, uy = ankle[0] - knee[0], ankle[1] - knee[1]
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    a = math.degrees(math.atan2(uy, ux))
    fy = ankle[1] + ANKLE
    # A foot in the air follows the shin, toe up: on the floor the boot stands flat.
    pitch = (a - 90) * 0.62 * art.clamp(-fy / 5.0)
    draw_boot(cv, ankle[0], fy, toe, near, pitch)
    colour = DENIM if near else mix(DENIM, DENIM_SHADE, 0.3)
    m = art.limb(cv, [hip, knee, ankle], 27.5, colour, LINE, 3.0, 25, shade=DENIM_SHADE,
                 light=DENIM_LIGHT if near else None, caps=(False, False))
    out = 9.5 * toe                                # the seam runs down the outside of the leg
    seam = [(q[0] - uy * out, q[1] + ux * out) for q in spline([hip, knee, ankle], closed=False, n=5)]
    for (x, y), (vx, vy) in along(seam, 5.5):
        stitch(cv, x, y, vx, vy, 2.8, 1.0, DENIM_LIGHT, None, m)
    if not near:                                   # the patch on his knee
        cx, cy = lerp(knee[0], ankle[0], 0.42) - uy * 2.5 * toe, lerp(knee[1], ankle[1], 0.42) + ux * 2.5 * toe
        corners = [(cx + ux * i * 7.5 - uy * j * 7.0, cy + uy * i * 7.5 + ux * j * 7.0) for i, j in ((-1, -1), (-1, 1), (1, 1.1), (1.1, -1))]
        patch(cv, corners, within=m, colour=mix(PATCH, DENIM, 0.5), shade=DENIM_SHADE, width=2.0)
    # The ruff of straw round the top of the boot.
    hem = (ankle[0] + ux * 2.5, ankle[1] + uy * 2.5)
    seed = 3 if near else 6
    tuft(cv, hem[0] - uy * 9, hem[1] + ux * 9, a + 102, 56, 12.0, 4, seed=seed, sway=sway, width=3.2)
    tuft(cv, hem[0] + uy * 9, hem[1] - ux * 9, a - 102, 56, 12.0, 4, seed=seed + 1, sway=sway, width=3.2)
    tuft(cv, hem[0], hem[1], a + 180, 90, 6.5, 4, seed=seed + 2, sway=sway * 0.5, width=3.0)


def draw_arm(cv, shoulder, target, p, near, grip="round", outward=1, sway=0.0):
    """A plaid flannel sleeve (the patch on its elbow, on the near arm), straw at the cuff,
    and a burlap mitten. Returns the sleeve's mask."""
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=outward)
    colour = PLAID if near else mix(PLAID, PLAID_SHADE, 0.22)
    m = art.limb(cv, [shoulder, elbow, wrist], 19.5, colour, LINE, 3.0, 17.5, caps=(True, False))
    m = m | cv.mask(oval(shoulder[0], shoulder[1], 9.75, 9.75, n=24))
    cv.shade(m, PLAID_SHADE, depth=6.5)

    def unit(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        return dx / d, dy / d
    u1, u2 = unit(shoulder, elbow), unit(elbow, wrist)
    bx, by = u1[0] + u2[0], u1[1] + u2[1]
    if math.hypot(bx, by) < 0.3:
        bx, by = u2
    bd = math.hypot(bx, by)
    bx, by = bx / bd, by / bd
    nx, ny = -by, bx
    ex, ey = elbow
    # The check runs along each half of the sleeve, so it is cut in two at the elbow.
    beyond = cv.mask([(ex + nx * 40, ey + ny * 40), (ex - nx * 40, ey - ny * 40),
                      (ex - nx * 40 + bx * 90, ey - ny * 40 + by * 90), (ex + nx * 40 + bx * 90, ey + ny * 40 + by * 90)])
    fore = m & beyond
    plaid(cv, m - beyond, shoulder, math.degrees(math.atan2(u1[1], u1[0])), 11.5)
    a = math.degrees(math.atan2(u2[1], u2[0]))
    plaid(cv, fore, wrist, a, 11.5)
    if near:
        cv.rim(m, PLAID_LIGHT, depth=2.0, alpha=0.75)
        corners = [(ex + nx * j * 6.4 + bx * i * 6.8, ey + ny * j * 6.4 + by * i * 6.8) for i, j in ((-1, -1), (1, -1.05), (1.1, 1), (-1, 1.1))]
        patch(cv, corners, within=m, thread=THREAD)
    # The cuff, and the straw sticking out of it round the mitten.
    cuff = [(wrist[0] - u2[1] * 14 - u2[0] * 5, wrist[1] + u2[0] * 14 - u2[1] * 5), (wrist[0] + u2[1] * 14 - u2[0] * 5, wrist[1] - u2[0] * 14 - u2[1] * 5),
            (wrist[0] + u2[1] * 14 + u2[0] * 2, wrist[1] - u2[0] * 14 + u2[1] * 2), (wrist[0] - u2[1] * 14 + u2[0] * 2, wrist[1] + u2[0] * 14 + u2[1] * 2)]
    cv.within(m, cuff, PLAID_SHADE, alpha=0.75)
    cv.paint(cv.line_mask(cuff[:2], 1.6) & m, LINE, 0.85)
    tuft(cv, wrist[0] - u2[0] * 2, wrist[1] - u2[1] * 2, a, 210, 17.5, 9, seed=1 if near else 2, sway=sway, width=3.0)
    hx, hy = wrist[0] + u2[0] * 8.5, wrist[1] + u2[1] * 8.5
    hm = art.hand(cv, hx, hy, 9.6, BURLAP, LINE, BURLAP_SHADE, kind=grip, angle=a, line_width=2.6)
    weave(cv, hm, (hx, hy), a, 3.8, 0.2)
    cv.rim(hm, BURLAP_LIGHT, depth=1.6, alpha=0.7)
    if grip != "open":                             # the mitten's thumb, on the side towards his middle
        tx, ty = (u2[1], -u2[0]) if near else (-u2[1], u2[0])
        thumb = cv.fill(oval(hx + tx * 6.6 - u2[0] * 1.5, hy + ty * 6.6 - u2[1] * 1.5, 5.2, 3.6, a, n=20), BURLAP, line=LINE, width=2.2)
        cv.shade(thumb, BURLAP_SHADE, depth=1.6)
    return m


def draw_body(cv, p):
    """The seat of his jeans, the flannel shirt with its patches, and the rope round his middle."""
    top = SHOULDER_Y + drop(p)
    waist = BELT_Y + p["crouch"] * 0.5
    hip = HIP_Y + p["crouch"]
    # The jeans' seat.
    seat = spline([(-38, waist - 3), (40, waist - 3), (42.5, hip - 2), (35, hip + 10), (11, hip + 11.5), (2, hip + 7), (-8, hip + 11.5),
                   (-31, hip + 10), (-40.5, hip - 2)], n=6)
    jm = cv.fill(seat, DENIM, line=LINE, width=3.0)
    cv.shade(jm, DENIM_SHADE, depth=7)
    cv.paint(cv.line_mask(spline([(3, waist + 2), (4.5, waist + 10), (3, hip + 8)], closed=False, n=5), 1.8) & jm, DENIM_DARK, 0.9)   # the fly
    for side in (-1, 1):                           # pockets, and creases at the top of each leg
        pocket = spline([(1 + side * 37, waist + 9), (1 + side * 28, waist + 7), (1 + side * 22, waist)], closed=False, n=5)
        cv.paint(cv.line_mask(pocket, 1.6) & jm, DENIM_DARK, 0.8)
        cv.paint(cv.line_mask([(1 + side * 6, hip + 5), (1 + side * 17, hip + 1)], 1.5) & jm, DENIM_DARK, 0.6)
    # The shirt: short and round, blousing over the rope.
    shirt = spline([(-31, top - 9), (-39, top + 3), (-40.5, top + 22), (-40, waist - 7), (-36.5, waist + 2), (0, waist + 5.5),
                    (38.5, waist + 2), (42, waist - 7), (42.5, top + 22), (40, top + 3), (32, top - 9), (0, top - 12)], n=8)
    m = cv.fill(shirt, PLAID, line=LINE, width=3.2)
    cv.shade(m, PLAID_SHADE, depth=10)
    cv.within(m, [(-50, waist - 5), (50, waist - 5), (50, waist + 8), (-50, waist + 8)], PLAID_SHADE, alpha=0.55)   # the hem, in the rope's shadow
    plaid(cv, m, (1.0, top + 6))
    cv.rim(m, PLAID_LIGHT, depth=2.2, alpha=0.7)
    # The button stand down the front, and its two buttons.
    stand = spline([(4.5, top - 8), (5.5, top + 20), (4.5, waist + 4)], closed=False, n=5)
    cv.paint(cv.line_mask(stand, 2.0) & m, mix(PLAID_DARK, LINE, 0.5))
    for by in (top + 14, top + 31):
        b = cv.fill(oval(11.5, by, 3.9, 3.9, n=18), SHIRT_BUTTON, line=LINE, width=1.8)
        cv.shade(b, mix(SHIRT_BUTTON, LINE, 0.3), depth=1.4)
    # Patches: a big one on his chest (half under the collar), one on his belly, one at his side.
    patch(cv, [(-25, top - 8), (-4, top - 6), (0, top + 12), (-12, top + 20), (-27, top + 10)], within=m, thread=THREAD)
    patch(cv, [(-33, top + 27), (-17, top + 25), (-15, top + 41), (-32, top + 43)], within=m, thread=THREAD)
    patch(cv, [(20, top + 18), (35, top + 15), (38, top + 32), (23, top + 35)], within=m, thread=THREAD)
    # The rope: twisted, round his middle, knotted at one side, its frayed ends hanging.
    belt = spline([(-39.5, waist - 3), (-12, waist + 1.5), (16, waist + 1.5), (42, waist - 3)], closed=False, n=8)
    rm = rope_line(cv, belt, 6.6, (0.0, waist))
    cv.rim(rm, ROPE_LIGHT, depth=1.2, alpha=0.6)
    kx, ky = -31.0, waist - 0.5
    sw = p["rope"]
    for side, length in ((-1, 16.0), (1, 21.0)):
        end = spline([(kx, ky), (kx + side * 2.5 - 1 + sw * 0.3, ky + length * 0.5), (kx + side * 4.5 - 2 + sw, ky + length)], closed=False, n=6)
        rope_line(cv, end, 5.2, (kx, ky))
        tx, ty = end[-1]
        for k in (-1, 1):                          # frayed ends
            fray = [(tx + k * 1.2, ty), (tx + k * 2.4 + sw * 0.12, ty + 3.2)]
            cv.stroke(fray, LINE, 2.6)
            cv.stroke(fray, ROPE, 1.2)
    knot = cv.fill(oval(kx, ky, 6.4, 5.6, n=20), ROPE, line=LINE, width=2.4)
    hatch(cv, knot, ROPE_SHADE, 4.0, 1.3, -40, 0.9, (kx, ky))
    return m


def draw_collar(cv, p, trimmings=True):
    """The ragged burlap collar over his shoulders, the straw poking out from under it, and
    the rope tied round his neck in a bow. (Without `trimmings`, only the collar itself: it
    is drawn again over the top of an arm.)"""
    top = SHOULDER_Y + drop(p)
    tie = NECK[1] + drop(p)
    sw = p["straw"]
    if trimmings:
        for x, y, a, spread, n, seed in ((-42, top - 5, 166, 44, 4, 21), (44, top - 5, 14, 44, 4, 22), (-15, top + 1, 106, 30, 2, 23),
                                         (13, top + 3, 78, 30, 2, 24)):
            tuft(cv, x, y, a, spread, 17 if n > 2 else 12, n, seed=seed, sway=sw * 0.6, width=3.6)
    k = 0.14 * sw                                  # the tatters stir a little
    hem = [(-28, tie - 1), (-56 + k, top - 9), (-44, top - 9.5), (-41 + k, top + 6), (-31, top - 7), (-23 + k, top + 2), (-12, top - 9),
           (1 + k, top + 8), (9, top - 6), (18 + k, top + 4), (27, top - 7), (39 + k, top + 7), (45, top - 9), (58 + k, top - 9),
           (33, tie - 1), (3, tie + 2.5)]
    m = cv.fill(hem, COLLAR, line=LINE, width=2.8)
    weave(cv, m, (0.0, top), 0.0, 4.8, 0.14)
    cv.shade(m, COLLAR_SHADE, depth=5)
    for x0, x1 in ((-15, -34), (-5, -14), (6, 4), (17, 23), (26, 42)):               # gathers
        cv.paint(cv.mask(art.ribbon([(x0, tie + 4), (x1, top - 5)], 2.0, 0.5, 0.0, 0.3)) & m, BURLAP_DEEP, 0.6)
    if not trimmings:
        return
    stitch(cv, -37, top - 8, 0.5, -0.86, 7.0, 1.9, THREAD, LINE)
    stitch(cv, 31, top - 4, 0.6, 0.8, 7.0, 1.9, THREAD, LINE)
    # The rope round his neck, and its bow.
    rope_line(cv, spline([(-27, tie - 2), (3, tie + 2), (33, tie - 2)], closed=False, n=6), 4.6, (0.0, tie))
    bx, by = 14.0, tie + 2.0
    tw = p["twine"]
    for side in (-1, 1):
        loop = spline([(bx, by), (bx + side * 9 + tw * 0.2, by + 4), (bx + side * 10 + tw * 0.45, by + 13), (bx + side * 4 + tw * 0.3, by + 9)], n=5)
        cv.stroke(loop, LINE, 5.2, closed=True)
        cv.stroke(loop, ROPE, 2.6, closed=True)
    for side, length in ((-1, 15.0), (1, 18.0)):
        end = spline([(bx, by + 1), (bx + side * 2.5 + tw * 0.3, by + length * 0.55), (bx + side * 5 + tw * 0.7, by + length)], closed=False, n=4)
        cv.stroke(end, LINE, 5.4)
        cv.stroke(end, ROPE, 2.8)
    cv.fill(oval(bx, by, 3.8, 3.4, n=14), ROPE, line=LINE, width=2.0)


# ---- the head
def button_eye(cv, x, y, r, kind, look, far=False):
    """A brown button for an eye, sewn on with a cross of thread: open, wide, sparkle, half,
    closed, happy, squint or spiral."""
    if kind in ("closed", "happy", "squint"):
        art.eye(cv, x, y - r * 0.1, r * 0.98, r * 1.08, kind, (0, 0), lash=LINE, far=far)
        return
    if kind == "wide":
        r *= 1.14
    lx, ly = look
    x, y = x + lx * r * 0.2, y + ly * r * 0.18
    # Where it presses into the sack: a dark socket, and a crease at its outer corner.
    cv.paint(cv.mask(oval(x - 1.4, y + 2.2, r * 1.12, r * 1.1, n=36)), BURLAP_DEEP, 0.75)
    side = 1 if far else -1
    cv.brush([(x + side * r * 1.2, y + r * 0.55), (x + side * r * 1.62, y + r * 0.2)], BURLAP_DEEP, 1.8, 0.6, taper=0.1)
    m = cv.fill(oval(x, y, r, r, n=40), BUTTON, line=LINE, width=2.8)
    cv.shade(m, BUTTON_SHADE, depth=r * 0.26)
    # Its raised rim, and the dished middle.
    cv.paint(cv.line_mask(oval(x, y, r * 0.70, r * 0.70, n=36), r * 0.13, closed=True) & m, BUTTON_SHADE, 0.9)
    cv.paint(cv.line_mask(arc_of(x, y, r * 0.84, -110, 10), r * 0.12) & m, BUTTON_LIGHT, 0.9)
    if kind == "spiral":
        pts = [(x + r * 0.62 * (k / 40) * math.cos(k * 0.5), y + r * 0.60 * (k / 40) * math.sin(k * 0.5)) for k in range(41)]
        cv.stroke(pts, LINE, r * 0.30)
        cv.stroke(pts, THREAD, r * 0.15)
    else:
        h = r * 0.36                               # the thread, crossed through its four holes
        for sx in (-1, 1):
            cross = [(x - sx * h, y - h), (x + sx * h, y + h)]
            cv.stroke(cross, LINE, r * 0.36)
        for sx in (-1, 1):
            cross = [(x - sx * h, y - h), (x + sx * h, y + h)]
            cv.stroke(cross, THREAD, r * 0.19)
    # Glints, so the buttons look bright and alive.
    if kind == "sparkle":
        art.sparkle(cv, x + r * 0.40, y - r * 0.42, r * 0.62, (255, 255, 255), None, 0.95)
        art.sparkle(cv, x - r * 0.42, y + r * 0.40, r * 0.32, (255, 255, 255), None, 0.9)
    elif kind != "spiral":
        cv.within(m, oval(x + r * 0.44, y - r * 0.46, r * 0.27, r * 0.17, 40), (255, 255, 255), 0.95)
        cv.within(m, oval(x - r * 0.50, y + r * 0.44, r * 0.11, r * 0.09), (255, 255, 255), 0.8)
    if kind == "half":                             # a burlap lid comes down over the top of the button
        edge_y = y - r * 0.16
        cover = [(x - r * 1.3, y - r * 1.5), (x + r * 1.3, y - r * 1.5), (x + r * 1.3, edge_y), (x, edge_y + r * 0.18),
                 (x - r * 1.3, edge_y)]
        cm = cv.mask(cover) & m.grown(cv.units(2.8))
        cv.paint(cm, BURLAP)
        weave(cv, cm, (x, y))
        cv.brush(spline([(x - r * 1.05, edge_y), (x, edge_y + r * 0.18), (x + r * 1.05, edge_y)], closed=False, n=5),
                 LINE, 2.6, 2.2, taper=0.2)


def arc_of(x, y, r, a0, a1, n=14):
    """Points along part of a circle (degrees, clockwise from the right)."""
    return [(x + r * math.cos(math.radians(lerp(a0, a1, i / (n - 1)))), y + r * math.sin(math.radians(lerp(a0, a1, i / (n - 1)))))
            for i in range(n)]


MOUTHS = {
    # how far the corners of the stitched line lift, how far the mouth is open under it, and how wide
    "smile": (1.0, 0.95, 0.30), "grin": (1.15, 1.6, 0.44), "open": (0.85, 2.4, 0.40), "smirk": (0.9, 0.0, 0.0),
    "flat": (0.1, 0.0, 0.0), "frown": (-0.7, 0.0, 0.0), "o": (0.3, 0.0, 0.0), "wavy": (0.0, 0.0, 0.0),
}


def stitched_mouth(cv, x, y, kind, w):
    """His mouth: a long line sewn across the sack with thick stitches over it, and a little
    open mouth under the middle of it. smile, grin, open, o, flat, wavy, frown or smirk; or
    (kind, how far open) for anything between."""
    opened = None
    if isinstance(kind, tuple):
        kind, opened = kind
    lift, gape, wide = MOUTHS[kind]
    gape = gape if opened is None else opened
    wide = wide or 0.30
    if kind == "wavy":
        pts = [(x - w * 0.42 + w * 0.84 * i / 6, y - 3 + w * 0.05 * (1 if i % 2 else -1)) for i in range(7)]
    else:
        h = w * 0.2 * lift
        left = h * (0.3 if kind == "smirk" else 1.0)
        pts = [(x - w * 0.5, y - left), (x - w * 0.34, y - left * 0.36), (x - w * 0.13, y), (x + w * 0.15, y),
               (x + w * 0.35, y - h * 0.36), (x + w * 0.5, y - h)]
    line = spline(pts, closed=False, n=6)
    gap = None
    cx = x + w * 0.12
    if gape > 0.02:
        # The open part hangs under the line: dark inside, a bit of tongue at the bottom.
        xa, xb = cx - w * wide / 2, cx + w * wide / 2
        upper = [q for q in line if xa <= q[0] <= xb]
        if len(upper) >= 2:
            (ax, ay), (bx, by) = upper[0], upper[-1]
            depth = 5.6 * gape
            lower = [(lerp(bx, ax, i / 10), lerp(by, ay, i / 10) + depth * math.sin(math.pi * i / 10) ** 0.75) for i in range(11)]
            mm = cv.fill(upper + lower, MOUTH, line=None)
            cv.within(mm, oval(cx + 1, max(ay, by) + depth * 1.02, w * wide * 0.36, depth * 0.5), TONGUE)
            cv.brush(lower, LINE, 2.4, 2.4, taper=0.0)
            gap = (xa - 1.5, xb + 1.5)
    elif kind == "o":
        mm = cv.fill(oval(cx, y + 2.5, 5.6, 6.8, n=24), MOUTH, line=LINE, width=2.4)
        cv.within(mm, oval(cx, y + 7.5, 4.0, 3.0), TONGUE)
        gap = (cx - 7.5, cx + 7.5)
    cv.brush(line, LINE, 2.7, 2.7, taper=0.06)
    stitches(cv, line, THREAD, spacing=w * 0.18, length=6.6, width=1.9, kind="tick", line=LINE, skip=gap)


def sack_shape(hx, hy):
    """The outline of his head: round, a little squarer at the cheeks, gathered in at the neck."""
    return spline([(hx - 2, hy - 52), (hx + 32, hy - 49), (hx + 53, hy - 33), (hx + 59.5, hy - 6), (hx + 57, hy + 17), (hx + 47, hy + 34),
                   (hx + 30, hy + 45), (hx + 4, hy + 49), (hx - 24, hy + 45), (hx - 43, hy + 35), (hx - 55, hy + 17), (hx - 58.5, hy - 7),
                   (hx - 52, hy - 34), (hx - 33, hy - 49)], n=8)


def push_head(cv, p):
    cv.push(rotate=p["tilt"] + HEAD_COCK, about=(NECK[0], NECK[1] + drop(p)), move=(0, p["nod"]))


def push_hat(cv, p):
    """The hat's own space: (0, 0) is the middle of its brim."""
    off, lift, tip = p["hat_off"], p["hat_lift"], p["hat_tip"]
    cv.push(move=(HEAD[0] + BRIM[0] + 2 * off + 5 * tip, HEAD[1] + BRIM[1] + drop(p) + 23 * off - lift + 6 * tip),
            rotate=HAT_COCK + 9 * off + 16 * tip - 0.25 * lift)


def draw_head(cv, p):
    """The sack: its weave and seams, the face, and the hat with his crow on it."""
    hx, hy = HEAD
    hy += drop(p)
    push_head(cv, p)
    m = cv.fill(sack_shape(hx, hy), BURLAP, line=LINE, width=3.2)
    cv.shade(m, BURLAP_SHADE, depth=11)
    weave(cv, m, (hx, hy), -3.0)
    for i in range(5):                             # slubs: thicker threads in the weave
        sx = hx - 44 + 22 * i + 8 * rnd(i, 1)
        sy = hy - 12 + 46 * rnd(i, 2)
        cv.paint(cv.mask(art.ribbon([(sx, sy), (sx + 12, sy - 0.6)], 1.6, 0.6, 0.4)) & m, WEAVE, 0.35)
    cv.rim(m, BURLAP_LIGHT, depth=2.6, alpha=0.75)
    # The shadow the brim casts on his brow (it goes with the hat).
    brim = brim_outline(BRIM_RX, BRIM_RY, p["brim"], 3)
    push_hat(cv, p)
    shadow = cv.mask(shifted(brim, -3.0, 8.0))
    cv.pop()
    cv.paint(shadow & m, BURLAP_SHADE, art.clamp(1 - p["hat_lift"] / 24.0))
    # A warm blush on the cheeks.
    eye_y = hy + 1.0
    for cx, cy, r in ((hx - 30, eye_y + 22, 9.0), (hx + 49, eye_y + 21, 7.0)):
        cv.soft(m, oval(cx, cy, r, r * 0.7), BLUSH, blur=4, alpha=0.42)
    # The seams down the sides of the sack, sewn with thick thread, and the gathers at the neck.
    for seam, n in (([(hx - 45, hy - 38), (hx - 52, hy - 13), (hx - 49, hy + 12), (hx - 39, hy + 31), (hx - 25, hy + 42)], 10.6),
                    ([(hx + 54, hy + 21), (hx + 47, hy + 33), (hx + 34, hy + 43)], 11.5)):
        seam = spline(seam, closed=False, n=6)
        cv.paint(cv.mask(art.ribbon(seam, 2.2, 2.2, 0.08)) & m, LINE, 0.9)
        stitches(cv, seam, THREAD, spacing=n, length=8.6, width=2.1, kind="tick", line=LINE)
    for x0, x1 in ((-12, -17), (2, 1), (16, 20)):
        cv.paint(cv.mask(art.ribbon([(hx + x0, hy + 47), (hx + x1, hy + 37)], 2.0, 0.4, 0.0, 0.3)) & m, BURLAP_DEEP, 0.7)
    # The face, turned a little to the right.
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    look = p["look"]
    button_eye(cv, hx - 14, eye_y, 13.2, kinds[0], look, far=False)
    button_eye(cv, hx + 36, eye_y - 0.5, 12.6, kinds[1], look, far=True)
    # The nose: an orange patch, stitched down along two sides.
    nx, ny = hx + 15.5, eye_y + 14.5
    nose = spline([(nx - 2.2, ny - 10), (nx + 2.4, ny - 10), (nx + 10.5, ny + 5), (nx + 8.6, ny + 9), (nx - 8.2, ny + 9.6),
                   (nx - 10.4, ny + 6)], n=4)
    nm = cv.fill(nose, NOSE, line=LINE, width=2.4)
    cv.shade(nm, NOSE_SHADE, depth=3.2)
    cv.within(nm, oval(nx + 2.2, ny - 2.6, 2.6, 4.2, 28), NOSE_LIGHT, alpha=0.9)
    for u in (0.3, 0.68):
        stitch(cv, lerp(nx - 2.2, nx - 10.4, u), lerp(ny - 10, ny + 6, u), 0.86, 0.5, 5.4, 1.5, LINE)
    for u in (0.25, 0.7):
        stitch(cv, lerp(nx - 8.2, nx + 8.6, u), ny + 9.4, 0.0, 1.0, 5.4, 1.5, LINE)
    stitched_mouth(cv, hx + 5, eye_y + 31.5, p["mouth"], 64)
    draw_hat(cv, p, brim)
    cv.pop()


# ---- the hat
def _even_angles(rx, ry, count):
    """Angles round an ellipse that are the same distance apart along its edge."""
    fine = [2 * math.pi * i / 720 for i in range(721)]
    pts = [(rx * math.cos(a), ry * math.sin(a)) for a in fine]
    run = [0.0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out, k = [], 0
    for i in range(count):
        want = run[-1] * i / count
        while run[k + 1] < want:
            k += 1
        out.append(lerp(fine[k], fine[k + 1], (want - run[k]) / max(run[k + 1] - run[k], 1e-9)))
    return out


_ANGLES = {}


def brim_sag(c, flap):
    """How far the brim hangs at `c` of the way out (-1 its left end, 1 its right): the left
    side flops, the right is held up. `flap` (a spring) lets both ends rise and fall."""
    return (SAG_LEFT + flap) * abs(c) ** 2.2 if c < 0 else (SAG_RIGHT + 0.7 * flap) * c * c


def brim_outline(rx, ry, flap, seed, shag=1.0, teeth=56):
    """The edge of the floppy brim, in the hat's own space: an ellipse seen a little from
    above, torn all round into pointed tufts of straw (longer at the ends, short at the back
    and over his eyes)."""
    key = (rx, ry, teeth)
    if key not in _ANGLES:
        _ANGLES[key] = _even_angles(rx, ry, teeth * 2)
    step = 2 * math.pi / (teeth * 2)
    pts = []
    for i, a in enumerate(_ANGLES[key]):
        a += 0.5 * step * (rnd(seed, i) - 0.5)
        c, s = math.cos(a), math.sin(a)
        x, y = rx * c, ry * s + brim_sag(c, flap)
        if i % 2:                                  # the tip of a tuft; the points between are the notches
            length = shag * (4.0 + 8.0 * rnd(seed, i + 50)) * (1.8 if rnd(seed, i + 90) > 0.76 else 1.0)
            length *= (0.42 + 0.58 * abs(c)) if s > 0 else (0.2 + 0.8 * abs(c) ** 2)
            dx, dy = c, 0.45 * s + 0.42
            d = max(math.hypot(dx, dy), 0.7)
            x, y = x + dx / d * length, y + dy / d * length
        pts.append((x, y))
    return pts


def crown_point(x, y):
    """A point of the crown, leaning over towards its top."""
    return (x + CROWN_LEAN * (-y / 78.0), y * CROWN if y < -18 else y)


# Loose stalks hanging from the brim: where on its edge (degrees: 0 its right end, 90 the
# front, 180 its left end), how long, and how curled.
BRIM_STALKS = ((-14, 17, 0.1), (8, 21, -0.12), (30, 15, 0.1), (52, 12, -0.1), (118, 11, 0.12), (140, 16, -0.1),
               (156, 25, 0.14), (170, 31, -0.08), (183, 26, 0.12), (196, 18, -0.1), (208, 12, 0.1))


def draw_hat(cv, p, brim):
    """The battered straw hat: a wide frayed brim, darker underneath; a tall dented crown with
    a blue patch; a green band with a sunflower in it; and his crow."""
    flap, sw = p["brim"], p["straw"]
    push_hat(cv, p)
    # The underside of the brim, showing below its edge.
    under = shifted(brim_outline(BRIM_RX - 4, BRIM_RY - 3, flap, 7, shag=1.25, teeth=44), -1.5, 5.5)
    um = cv.fill(under, HAT_DEEP, line=LINE, width=2.6)
    cv.shade(um, mix(HAT_DEEP, LINE, 0.35), depth=4)
    # The brim.
    bm = cv.fill(brim, HAT, line=LINE, width=2.8)
    for scale in (0.84, 0.66):                     # rows of plaited straw round it
        ring = [(BRIM_RX * scale * math.cos(a), BRIM_RY * scale * math.sin(a) + brim_sag(scale * math.cos(a), flap))
                for a in (2 * math.pi * i / 48 for i in range(48))]
        cv.paint(cv.line_mask(ring, 1.5, closed=True) & bm, HAT_ROW, 0.5)
    for i in range(30):                            # strands running out to the edge
        a = math.radians(-24 + 228 * (i + rnd(i, 71)) / 30)
        c, s = math.cos(a), math.sin(a)
        r0, r1 = 0.60 + 0.16 * rnd(i, 72), 0.90 + 0.10 * rnd(i, 73)
        seg = [(BRIM_RX * c * r0, BRIM_RY * s * r0 + brim_sag(c * r0, flap)), (BRIM_RX * c * r1, BRIM_RY * s * r1 + brim_sag(c * r1, flap))]
        cv.paint(cv.line_mask(seg, 1.2) & bm, HAT_LIGHT if i % 3 == 0 else HAT_ROW, 0.7)
    cv.within(bm, oval(-12, 6, 64, 13.5), HAT_SHADE, alpha=0.8)            # the crown's shadow
    cv.shade(bm, HAT_SHADE, depth=5)
    cv.rim(bm, HAT_LIGHT, depth=2.0, alpha=0.85)
    for a, length, curl in BRIM_STALKS:            # loose stalks hanging from its edge
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        x, y = BRIM_RX * 0.93 * c, BRIM_RY * 0.93 * s + brim_sag(0.93 * c, flap)
        hang = math.degrees(math.atan2(0.5 * s + 0.62, c * 0.75))
        straw(cv, x, y, hang + sw * 1.2 + 0.5 * flap * (1 if c < 0 else -1), length, 3.4, curl=curl, tone=int(abs(a)) % 3)
    # Wisps sticking out of the crown, behind it.
    for x, y, a, length in ((-21, -77, -112, 8), (-12, -76, -72, 6), (31, -70, -42, 9), (46, -34, -12, 11), (-55, -24, 196, 12),
                            (-56, -12, 168, 9)):
        wx, wy = crown_point(x, y)
        straw(cv, wx, wy, a + sw * 0.8, length, 2.8, curl=0.15, tone=int(abs(x)) % 3, line_width=1.3)
    # The crown: tall, dented on top, leaning.
    crown = spline([crown_point(x, y) for x, y in ((-56, -3), (-55, -30), (-47, -56), (-33, -73), (-17, -79), (-3, -74), (11, -79),
                                                   (28, -73), (40, -57), (48, -30), (54, -3), (30, 6), (-2, 9), (-34, 6))], n=8)
    cm = cv.fill(crown, HAT, line=LINE, width=3.2)
    cv.shade(cm, HAT_SHADE, depth=12)
    for k in range(1, 6):                          # rows of plaited straw
        row = spline([crown_point(-60, -3 - k * 13), crown_point(-2, 7 - k * 12), crown_point(58, -3 - k * 13)], closed=False, n=6)
        cv.paint(cv.line_mask(row, 1.5) & cm, HAT_ROW, 0.42)
    for i in range(13):                            # scratches of weave: a few strokes one way, one or two across
        x, y = crown_point(-40 + 78 * rnd(i, 61), -24 - 46 * rnd(i, 62))
        a = math.radians((-34 if i % 2 else 38) + 24 * (rnd(i, 63) - 0.5))
        c, s = math.cos(a), math.sin(a)
        colour = HAT_LIGHT if i % 3 == 0 else HAT_ROW
        for j in (-1, 0, 1):
            ox, oy = -s * j * 3.0, c * j * 3.0
            ln = 5.0 + 3.0 * rnd(i, 64 + j)
            cv.paint(cv.line_mask([(x + ox - c * ln, y + oy - s * ln), (x + ox + c * ln, y + oy + s * ln)], 1.1) & cm, colour, 0.8)
        cv.paint(cv.line_mask([(x + s * 6, y - c * 6), (x - s * 6, y + c * 6)], 1.1) & cm, colour, 0.8)
    cv.rim(cm, HAT_LIGHT, depth=2.4, alpha=0.85)
    cv.paint(cv.mask(art.ribbon(spline([crown_point(-4, -73), crown_point(1, -58), crown_point(5, -46)], closed=False, n=4), 3.0, 0.8,
                                0.0, 0.3)) & cm, HAT_SHADE, 0.9)                # the dent
    patch(cv, [crown_point(-39, -60), crown_point(-14, -63), crown_point(-11, -37), crown_point(-37, -33)], within=cm, width=2.4)
    # The band, round the bottom of the crown.
    band = spline([crown_point(x, y) for x, y in ((-57.5, -17.5), (-30, -8.5), (-2, -5.5), (30, -8.5), (53.5, -17.5), (54.5, -3),
                                                  (30, 6), (-2, 9), (-34, 6), (-56.5, -3))], n=5)
    nm = cv.fill(band, BAND, line=LINE, width=2.6)
    cv.shade(nm, BAND_SHADE, depth=4.5)
    cv.paint(cv.line_mask(spline([crown_point(-54, -12), crown_point(-2, -1.5), crown_point(50, -12)], closed=False, n=6), 2.2) & nm,
             BAND_LIGHT, 0.7)
    draw_sunflower(cv, 30.0, -9.0, 16.5)
    if p["crow"] is not None:
        x, y = crow_perch(float(p["crow"]), flap)
        crow(cv, x, y, 1.0, p["crow_kind"], p["crow_face"], p["crow_flap"], p["crow_look"], p["crow_hop"])
    cv.pop()


def crow_perch(u, flap=0.0):
    """Where his crow stands on the hat: u = 1 is its place out on the brim, 0 the top of the
    crown, and between them it is in the air, on its way up the side of the crown."""
    (x0, y0), (x1, y1) = CROW_TOP, CROW_HOME
    return lerp(x0, x1, u), lerp(y0, y1, u) - 12 * math.sin(math.pi * u) + brim_sag(x1 / BRIM_RX, flap) * u


def draw_sunflower(cv, x, y, r):
    """A sunflower: two leaves, two rings of pointed petals and a seedy middle."""
    for tip, bulge in (((-27, -12), (-9, -15)), ((-25, 12), (-16, 2))):
        leaf = spline([(x - 4, y), (x + bulge[0], y + bulge[1]), (x + tip[0], y + tip[1]),
                       (x + tip[0] * 0.55 - bulge[1] * 0.3, y + tip[1] * 0.55 + 6)], n=5)
        lm = cv.fill(leaf, LEAF, line=LINE, width=2.0)
        cv.shade(lm, LEAF_SHADE, depth=3)
        cv.paint(cv.line_mask([(x - 6, y + tip[1] * 0.2), (x + tip[0] * 0.9, y + tip[1] * 0.92)], 1.1) & lm, LEAF_LIGHT, 0.8)
    for ring, (turn_, reach, colour) in enumerate(((15.0, 1.0, PETAL_SHADE), (0.0, 0.94, PETAL))):
        for k in range(12):
            a = math.radians(k * 30 + turn_)
            c, s = math.cos(a), math.sin(a)
            petal = [(x + c * r * 0.34 - s * r * 0.17, y + s * r * 0.34 + c * r * 0.17), (x + c * r * 0.72 - s * r * 0.15, y + s * r * 0.72 + c * r * 0.15),
                     (x + c * r * reach, y + s * r * reach), (x + c * r * 0.72 + s * r * 0.15, y + s * r * 0.72 - c * r * 0.15),
                     (x + c * r * 0.34 + s * r * 0.17, y + s * r * 0.34 - c * r * 0.17)]
            pm = cv.fill(petal, colour, line=LINE, width=1.5)
            if ring:
                cv.shade(pm, PETAL_SHADE, depth=1.4)
    cm = cv.fill(oval(x, y, r * 0.43, r * 0.41, n=24), SEEDS, line=LINE, width=1.8)
    cv.paint(cv.line_mask(oval(x, y, r * 0.27, r * 0.26, n=20), 1.3, closed=True) & cm, SEEDS_LIGHT, 0.8)
    cv.within(cm, oval(x + r * 0.12, y - r * 0.14, r * 0.13, r * 0.09, 30), (214, 160, 100), alpha=0.9)


# ---- the crow
def crow(cv, x, y, s=1.0, kind="sit", face=1, flap=0.0, look=0.0, hop=0.0):
    """His crow, standing on (x, y): sit, caw, peck (peering down), sleep, hop or fly
    (`flap` -1 to 1). It is a cheerful bird: its beak is a little open even when it sits."""
    cv.push(move=(x, y - hop), scale=(face * s, s))
    flying = kind == "fly"
    squash = 0.12 if kind == "hop" and hop < 2 else 0.0
    cv.push(scale=(1 + squash, 1 - squash))
    by = -17.0 if not flying else -11.0            # the middle of its body
    for fx in (-3.5, 4.0):                         # feet: standing, or tucked up behind
        parts = [[(fx - 1, by + 9), (fx - 6, by + 13)]] if flying else [[(fx, -8), (fx, -0.5)], [(fx - 3.0, 0), (fx + 4.5, 0)]]
        for seg in parts:
            cv.stroke(seg, LINE, 3.8)
        for seg in parts:
            cv.stroke(seg, CROW_FOOT, 1.6)
    for dy, ln in ((-5.5, 15.0), (5.0, 14.0), (0.0, 17.5)):                           # tail feathers
        feather = spline([(-9, by + 1), (-9 - ln * 0.6, by - 3.2 + dy * 0.6), (-9 - ln, by + dy), (-9 - ln * 0.55, by + 3.8 + dy * 0.7)], n=4)
        fm = cv.fill(feather, CROW_SHADE, line=LINE, width=1.9)
        cv.rim(fm, CROW_SHEEN, depth=1.0, alpha=0.5)
    puffed = 1.1 if kind == "sleep" else 1.0
    bm = cv.fill(oval(0, by, 15.5 * puffed, 13 * puffed, -10, n=36), CROW, line=LINE, width=2.4)
    cv.within(bm, oval(6, by + 5, 9.5, 7), CROW_BELLY, alpha=0.9)
    cv.shade(bm, CROW_SHADE, depth=4)
    cv.rim(bm, CROW_SHEEN, depth=1.5, alpha=0.7)
    # The wing: folded at its side, or flapping.
    if flying or abs(flap) > 0.05:
        for side, k in ((-1, 0.8), (1, 1.0)):
            tip = (-3 - 5 * side, by - 22 * flap * k - 3)
            wing = spline([(-7, by - 2), (tip[0] - 11, tip[1] - 2), (tip[0] - 3, tip[1] + 4), (tip[0] + 6, tip[1] + 7),
                           (7, by + 2)], n=4)
            wm = cv.fill(wing, CROW_SHADE if side < 0 else CROW, line=LINE, width=2.0)
            cv.paint(cv.line_mask([(tip[0] - 6, tip[1] + 2), (0, by)], 1.2) & wm, CROW_SHEEN, 0.6)
            cv.paint(cv.line_mask([(tip[0] + 1, tip[1] + 5), (3, by + 1)], 1.2) & wm, CROW_SHEEN, 0.45)
    else:
        wing = spline([(-9, by - 5), (5, by - 6.5), (9.5, by + 1), (2, by + 8), (-12, by + 7.5), (-18, by + 4)], n=4)
        wm = cv.fill(wing, CROW_SHADE, line=LINE, width=2.0)
        for a, b in (((-10, by + 1.5), (5, by - 1.5)), ((-11, by + 5), (3, by + 3))):
            cv.paint(cv.line_mask([a, b], 1.2) & wm, CROW_SHEEN, 0.6)
    # The head: tilted up to caw, down to peer, or tucked in to sleep.
    tilt = {"caw": -24.0, "peck": 36.0, "sleep": 14.0}.get(kind, -4.0) + 10 * look
    hx, hy = (10, by - 14) if kind != "sleep" else (7.5, by - 9)
    cv.push(rotate=tilt, about=(hx - 2, hy + 6))
    for k in (-1, 1):                              # a tuft on its head
        cv.brush([(hx - 3 + k * 2, hy - 8), (hx - 6 + k * 4, hy - 16)], LINE, 3.4, 0.8, taper=0.0, taper_end=0.5)
    hm = cv.fill(oval(hx, hy, 10.8, 10.2, n=32), CROW, line=LINE, width=2.4)
    cv.shade(hm, CROW_SHADE, depth=3)
    cv.rim(hm, CROW_SHEEN, depth=1.4, alpha=0.7)
    gape = {"caw": 1.0, "peck": 0.12, "sleep": 0.0, "fly": 0.6}.get(kind, 0.55)
    upper = [(hx + 7.5, hy - 4), (hx + 21, hy - 0.5 - 4.5 * gape), (hx + 8, hy + 2.5)]
    lower = [(hx + 7.5, hy + 1), (hx + 17.5, hy + 3 + 5.5 * gape), (hx + 7, hy + 5.8)]
    cv.fill(lower, BEAK_SHADE, line=LINE, width=1.6)
    if gape > 0.3:
        cv.fill([(hx + 8, hy + 0.5), (hx + 17, hy + 0.5 - 2.5 * gape), (hx + 15.5, hy + 2.6 + 4.2 * gape), (hx + 8, hy + 3)], (150, 52, 48))
    um = cv.fill(upper, BEAK, line=LINE, width=1.6)
    cv.within(um, oval(hx + 12, hy - 2.4, 3.4, 1.2, -8), (255, 226, 160), alpha=0.9)
    if kind == "sleep":
        cv.brush(spline([(hx + 0.5, hy - 1), (hx + 4, hy + 1.4), (hx + 7.5, hy - 1)], closed=False, n=4), (226, 228, 250), 1.9, 1.9, taper=0.2)
    else:
        em = cv.fill(oval(hx + 3.6, hy - 2.4, 5.2, 5.6, n=22), (255, 255, 255), line=LINE, width=1.4)
        cv.within(em, oval(hx + 4.8 + 0.9 * look, hy - 2.0, 2.9, 3.4, n=16), (24, 22, 34))
        cv.within(em, oval(hx + 3.8, hy - 3.8, 1.25, 1.25, n=8), (255, 255, 255))
    cv.pop()
    cv.pop()
    cv.pop()


# ---------------------------------------------------------------- the whole of him
def facing(spin):
    """How wide he is drawn when he has turned `spin` degrees round (he is flat, like a card:
    turning, he narrows to nothing and comes back facing the other way)."""
    c = math.cos(math.radians(spin))
    return math.copysign(max(abs(c), 0.14), c)


def push_figure(cv, p):
    q = p["squash"]
    side = (-1.0 if p["flip"] else 1.0) * facing(p["spin"])
    cv.push(move=(p["x"], p["y"]), rotate=p["lean"], scale=(side * (1 + q * 0.6), 1 - q))


def where(pose, x, y, space="hat"):
    """Where a point of his hat (or of his head, or of his body) is in the scene, in a pose."""
    p = {**BASE, **pose}
    cv = art.Canvas(0, 0, 1, 1, 1.0)
    push_figure(cv, p)
    if space in ("head", "hat"):
        push_head(cv, p)
    if space == "hat":
        push_hat(cv, p)
    return cv.at(x, y)


def hand_of(pose, side="front"):
    """Where the middle of a mitten is, in his own space, in a pose."""
    p = {**BASE, **pose}
    shoulder = front_shoulder(p) if side == "front" else back_shoulder(p)
    target = p[side + "_hand"] or hand_rest(side, p)
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=p[side + "_elbow"])
    d = math.hypot(wrist[0] - elbow[0], wrist[1] - elbow[1]) or 1.0
    return wrist[0] + (wrist[0] - elbow[0]) / d * 8.5, wrist[1] + (wrist[1] - elbow[1]) / d * 8.5


def own_point(pose, x, y):
    """The point of his own space (before he leans, squashes or moves) that is at (x, y) in the
    scene, in a pose: where() the other way round."""
    p = {**BASE, **pose}
    cv = art.Canvas(0, 0, 1, 1, 1.0)
    push_figure(cv, p)
    ox, oy, _ = np.linalg.inv(cv.m) @ np.array([x, y, 1.0])
    return float(ox), float(oy)


def hands_on(p, grip, front_elbow=1, back_elbow=-1):
    """Puts the middles of both his mittens on `grip`, a point of the scene, however the rest of
    him leans, squashes or moves in the pose p: that is where the app draws the fishing rod."""
    q = {**BASE, **p}
    gx, gy = own_point(q, *grip)
    for side, shoulder, elbow in (("front", front_shoulder(q), front_elbow), ("back", back_shoulder(q), back_elbow)):
        wrist = (gx, gy)
        for _ in range(12):                        # the wrist is 8.5 units short of the mitten's middle, along the forearm
            e, w = bend(shoulder, UPPER, FORE, wrist, outward=elbow)
            d = math.hypot(w[0] - e[0], w[1] - e[1]) or 1.0
            wrist = (gx - (w[0] - e[0]) / d * 8.5, gy - (w[1] - e[1]) / d * 8.5)
        p[side + "_hand"], p[side + "_elbow"] = wrist, elbow
    return p


def render(pose, density=DENSITY):
    """One frame: Scarecrow in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    push_figure(cv, p)
    sw = p["straw"]
    arms = [(False, back_shoulder(p), p["back_hand"] or hand_rest("back", p), p["back_grip"], p["back_elbow"]),
            (True, front_shoulder(p), p["front_hand"] or hand_rest("front", p), p["front_grip"], p["front_elbow"])]
    if not p["back_front"]:
        near, shoulder, target, grip, elbow = arms.pop(0)
        draw_arm(cv, shoulder, target, p, near, grip, outward=elbow, sway=sw)
    hip_y = HIP_Y + p["crouch"]
    (fx, fy), (bx, by) = p["feet"]
    draw_leg(cv, (17, hip_y), (bx, by), p, False, p["toes"][1], sway=sw)
    draw_leg(cv, (-15, hip_y), (fx, fy), p, True, p["toes"][0], sway=sw)
    draw_body(cv, p)
    if p["arms_behind"]:
        for near, shoulder, target, grip, elbow in arms:
            draw_arm(cv, shoulder, target, p, near, grip, outward=elbow, sway=sw)
        arms = []
    draw_collar(cv, p)
    draw_head(cv, p)
    if p["held"] is not None:
        p["held"](cv)
    for near, shoulder, target, grip, elbow in arms:
        m = draw_arm(cv, shoulder, target, p, near, grip, outward=elbow, sway=sw)
        # The top of the sleeve goes under the collar: the collar is drawn again, over the shoulder only.
        cv.clip = cv.mask(oval(shoulder[0], shoulder[1], 14, 14, n=24)) & m.grown(cv.units(3.0))
        draw_collar(cv, p, trimmings=False)
        cv.clip = None
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- things in the scene
def hay_bale(cv, x0=-66.0, x1=70.0, top=-48.0):
    """The hay bale he sits on: a block of golden hay tied with twine, wisps poking out."""
    for i in range(9):                            # wisps along the top, behind
        x = lerp(x0 + 8, x1 - 8, i / 8)
        straw(cv, x, top + 4, -90 + 50 * (rnd(i, 30) - 0.5), 8 + 6 * rnd(i, 31), 2.8, tone=i, line_width=1.2)
    shape = spline([(x0, top + 6), (x0 + 6, top), (x1 - 6, top - 1), (x1, top + 5), (x1 + 1, -4), (x1 - 5, 0), (x0 + 5, 0),
                    (x0 - 1, -5)], n=5)
    m = cv.fill(shape, BALE, line=LINE, width=3.0)
    hatch(cv, m, BALE_SHADE, 5.0, 1.0, 84, 0.45)
    hatch(cv, m, BALE_LIGHT, 9.0, 1.0, 98, 0.5, (3.0, 0.0))
    cv.shade(m, BALE_SHADE, depth=8)
    cv.rim(m, BALE_LIGHT, depth=2.0, alpha=0.8)
    cv.within(m, [(x0, top - 2), (x1, top - 2), (x1, top + 7), (x0, top + 7)], BALE_LIGHT, alpha=0.45)   # its top, in the light
    for bx in (x0 + 16, x1 - 14):                 # two bands of twine
        band = [(bx - 2.5, top), (bx + 2.5, top), (bx + 3.5, 0), (bx - 1.5, 0)]
        cv.paint(cv.mask(band).grown(cv.units(1.2)) & m, LINE)
        cv.paint(cv.mask(band) & m, BALE_TWINE)
    for i in range(5):                            # wisps at the sides
        straw(cv, x1 - 1, top + 8 + 6 * i, -10 + 30 * (rnd(i, 32) - 0.5), 6 + 5 * rnd(i, 33), 2.6, tone=i + 1, line_width=1.1)
        straw(cv, x0 + 1, top + 10 + 6 * i, 190 + 30 * (rnd(i, 34) - 0.5), 6 + 5 * rnd(i, 35), 2.6, tone=i + 2, line_width=1.1)


def pumpkin(cv, x, y, r, lit=0.0, size=1.0, tilt=0.0):
    """A pumpkin resting on (x, y): ribbed, a curly stem; `lit` lights the friendly face carved
    in it from inside."""
    if size <= 0.01:
        return
    r *= size
    cv.push(rotate=tilt, about=(x, y - r * 0.82))
    if lit > 0:
        cv.paint(cv.mask(oval(x, y - r * 0.85, r * 2.0, r * 1.7, n=40)).blurred(cv.units(r * 0.6)), GLOW, 0.35 * lit)
    cy = y - r * 0.82
    for dx, w, tone in ((-0.52, 0.56, 0.35), (0.52, 0.56, 0.35), (-0.26, 0.6, 0.15), (0.26, 0.6, 0.15), (0.0, 0.62, 0.0)):
        lm = cv.fill(oval(x + dx * r, cy, w * r, r * 0.82, n=36), mix(PUMPKIN, PUMPKIN_SHADE, tone), line=LINE, width=2.4)
        cv.shade(lm, PUMPKIN_SHADE, depth=r * 0.18)
        if dx >= 0:
            cv.rim(lm, PUMPKIN_LIGHT, depth=r * 0.06, alpha=0.7)
    # The stem, with a curl of vine.
    stem = [(x - r * 0.08, cy - r * 0.7), (x + r * 0.10, cy - r * 0.72), (x + r * 0.16, cy - r * 1.05), (x + r * 0.02, cy - r * 1.08)]
    sm = cv.fill(stem, PUMPKIN_STEM, line=LINE, width=2.0)
    cv.shade(sm, mix(PUMPKIN_STEM, LINE, 0.3), depth=2)
    curl = spline([(x + r * 0.12, cy - r * 0.9), (x + r * 0.42, cy - r * 1.05), (x + r * 0.5, cy - r * 0.85), (x + r * 0.36, cy - r * 0.8)],
                  closed=False, n=5)
    cv.stroke(curl, LINE, 3.0)
    cv.stroke(curl, LEAF, 1.3)
    # A friendly face, carved in: dark until it is lit.
    inside = mix((90, 40, 24), GLOW, lit)
    for side in (-1, 1):
        ex = x + side * r * 0.3
        cv.fill([(ex - r * 0.13, cy - r * 0.05), (ex + r * 0.13, cy - r * 0.05), (ex, cy - r * 0.3)], inside, line=LINE, width=1.6)
    cv.fill([(x - r * 0.07, cy + r * 0.08), (x + r * 0.07, cy + r * 0.08), (x, cy - r * 0.04)], inside, line=LINE, width=1.4)
    grin = [(x - r * 0.45, cy + r * 0.18), (x - r * 0.2, cy + r * 0.28), (x - r * 0.1, cy + r * 0.22), (x, cy + r * 0.3),
            (x + r * 0.1, cy + r * 0.22), (x + r * 0.2, cy + r * 0.28), (x + r * 0.45, cy + r * 0.18), (x + r * 0.24, cy + r * 0.46),
            (x, cy + r * 0.5), (x - r * 0.24, cy + r * 0.46)]
    gm = cv.fill(grin, inside, line=LINE, width=1.6)
    if lit > 0:
        cv.within(gm, oval(x, cy + r * 0.38, r * 0.2, r * 0.08), GLOW_HOT, alpha=lit)
    cv.pop()


def maple_leaf(cv, x, y, size, angle, colour, alpha=1.0):
    """A small maple leaf, turned `angle` degrees."""
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        rr = size * (0.5 + 0.5 * abs(math.cos(2.5 * a)) ** 0.8)
        pts.append((x + rr * math.cos(a + math.radians(angle)), y + rr * math.sin(a + math.radians(angle))))
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(1.3)), LINE, alpha)
    cv.paint(m, colour, alpha)
    cv.shade(m, mix(colour, (60, 20, 20), 0.35), depth=size * 0.3, alpha=alpha)
    for k in (-1, 0, 1):
        a = math.radians(angle - 90 + k * 55)
        cv.stroke([(x, y), (x + size * 0.7 * math.cos(a), y + size * 0.7 * math.sin(a))], mix(colour, LINE, 0.45), 0.9, alpha=alpha * 0.8)
    a = math.radians(angle + 90)
    cv.stroke([(x, y), (x + size * 0.9 * math.cos(a), y + size * 0.9 * math.sin(a))], LINE, 1.5, alpha=alpha)


def moon(cv, x, y, r, alpha):
    """The harvest moon: big, low and orange, glowing."""
    if alpha <= 0:
        return
    cv.paint(cv.mask(oval(x, y, r * 1.5, r * 1.5, n=48)).blurred(cv.units(r * 0.35)), MOON_GLOW, 0.4 * alpha)
    m = cv.mask(oval(x, y, r, r, n=56))
    cv.paint(m.grown(cv.units(1.6)), (170, 110, 60), alpha)
    cv.paint(m, MOON, alpha)
    cv.shade(m, MOON_SHADE, depth=r * 0.22, alpha=alpha, soft=r * 0.05)
    for cx, cy, cr in ((-0.35, -0.2, 0.18), (0.2, 0.25, 0.13), (0.3, -0.35, 0.09), (-0.1, 0.45, 0.08)):
        cv.paint(cv.mask(oval(x + cx * r, y + cy * r, cr * r, cr * r * 0.9)) & m, MOON_SHADE, 0.55 * alpha)


def heart(cv, x, y, size, alpha=1.0):
    pts = [(x + size * 16 * math.sin(a) ** 3 / 16, y - size * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a)
                                                           - math.cos(4 * a)) / 16) for a in [i * 2 * math.pi / 40 for i in range(40)]]
    m = cv.mask(pts)
    cv.paint(m.grown(cv.units(1.9)), LINE, alpha)
    cv.paint(m, HEART, alpha)
    cv.within(m, oval(x - size * 0.35, y - size * 0.35, size * 0.22, size * 0.14, -30), (255, 220, 226), alpha * 0.9)


def dust(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, DUST, (150, 126, 96), alpha, seed=seed, shade=(206, 184, 146))


def magic_puff(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, (255, 240, 200), (200, 140, 80), alpha, seed=seed, shade=(250, 214, 150))
    for k in range(5):
        a = 2 * math.pi * (k / 5 + rnd(seed, k) * 0.1)
        art.sparkle(cv, x + r * 1.2 * math.cos(a), y + r * 1.0 * math.sin(a), 6 + 3 * rnd(seed, k + 5), (255, 250, 220), LINE, alpha)


def sparkles(cv, places, size, alpha, colour=(255, 246, 200)):
    for k, (x, y) in enumerate(places):
        art.sparkle(cv, x, y, size + 2.5 * (k % 2), colour, LINE, alpha, rot=18 * k)


# ---------------------------------------------------------------- what Scarecrow does
# Where an arm can be: the angle of the wrist from the shoulder (0 to the right, 90 down, 180
# to the left, 270 or -90 up), how far from it, and which way the elbow points.
F_HIP, B_HIP = (90.0, 40.0, 1), (87.0, 40.0, -1)                # hands on his hips, elbows out
F_REST, B_REST = (97.0, 53.0, 1), (83.0, 50.0, -1)              # hanging by his sides
F_UP, B_UP = (230.0, 52.0, -1), (-50.0, 52.0, 1)                # flung up
F_WIDE, B_WIDE = (205.0, 54.0, -1), (-25.0, 54.0, 1)            # out wide
F_CLAP, B_CLAP = (32.0, 32.0, 1), (143.0, 30.0, -1)             # together in front of his chest
F_COLLAR, B_COLLAR = (14.0, 22.0, 1), (166.0, 20.0, -1)         # at his collar
SEAT = dict(crouch=11.0, feet=((-27.0, -6.0), (29.0, -6.0)))     # on his hay bale: knees apart, feet dangling
F_LAP, B_LAP = (88.0, 44.0, 1), (90.0, 44.0, -1)                # resting on his knees, sitting


def swing(a, b, u):
    """An arm `u` of the way from one place to another (see F_HIP and the rest). The wrist
    goes round the shoulder, not through it; and where the elbow has to turn over, the arm
    swings out straight on the way, as a floppy arm does, so nothing pops."""
    ang, r = lerp(a[0], b[0], u), lerp(a[1], b[1], u)
    elbow = lerp(a[2], b[2], smooth(u, 0.3, 0.7))
    if a[2] * b[2] < 0:
        r = lerp(r, REACH, math.sin(math.pi * u) ** 2)
    return (ang, r, elbow)


def arms(p, front=None, back=None):
    """Puts his arms where `front` and `back` say (angle, reach, elbow) in the pose p."""
    q = {**BASE, **p}
    for side, shoulder, arm in (("front", front_shoulder(q), front), ("back", back_shoulder(q), back)):
        if arm is not None:
            a = math.radians(arm[0])
            p[side + "_hand"] = (shoulder[0] + arm[1] * math.cos(a), shoulder[1] + arm[1] * math.sin(a))
            p[side + "_elbow"] = arm[2]
    return p


def key(t, *keys):
    """A number that eases from each (time, value) to the next."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return lerp(v0, v1, smooth(t, t0, t1))
    return keys[-1][1]


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def walk_feet(t, period=0.5, stride=30.0, lift=10.0):
    """Both feet through a walking step, on the spot: the foot on the ground slides back as
    fast as the mate is carried along, the other swings forward through the air."""
    feet = []
    for base, off in ((-12.0, 0.0), (14.0, 0.5)):
        f = (t / period + off) % 1.0
        if f < 0.5:
            x, y = stride / 2 - stride * (f / 0.5), 0.0
        else:
            u = (f - 0.5) / 0.5
            x, y = -stride / 2 + stride * (u * u * (3 - 2 * u)), -lift * math.sin(math.pi * u)
        feet.append((base + x, y))
    return tuple(feet)


def between(a, b, u):
    """The point `u` of the way from a to b."""
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u)


def arc_path(a, b, u, height):
    """A point `u` of the way from a to b, along an arc `height` units high."""
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u) - height * math.sin(math.pi * u)


def breeze(t, period=4.0):
    """Standing with a hand on his hip, swaying gently in the wind (the springs add the
    follow-through)."""
    s = wave(t, period)
    p = dict(lean=1.2 * s, tilt=2.2 * wave(t, period, -0.12), straw=5 * wave(t, period / 2), brim=2.5 * wave(t, period / 1.5),
             rope=3 * s, twine=2 * wave(t, period / 2))
    return arms(p, (F_HIP[0] + 1.2 * s, F_HIP[1] + 0.6 * wave(t, period, 0.25), 1), (B_REST[0] - 2.0 * s, B_REST[1], -1))


def idle(t):
    """Standing about with a hand on his hip, swaying in the breeze. His crow flutters up from
    the brim to the top of his hat, peers down at him and caws, and flutters home; a straw
    slips out of his sleeve, and he catches it and tucks it back into his collar. (The app
    adds the breathing.)"""
    p = dict(breeze(t), eyes=blink(t, (0.7, 4.5, 7.4)) or "open", mouth="smile")
    front = []
    # The crow: a crouch, a flutter up to the top of the crown, a look and a caw, and home again.
    up, down = smooth(t, 1.25, 1.8), smooth(t, 3.7, 4.25)
    aloft = 0 < up < 1 or 0 < down < 1
    ready = 1.05 < t <= 1.25 or 3.5 < t <= 3.7 or 1.8 <= t < 1.92 or 4.25 <= t < 4.37       # crouched to jump, or landing
    p.update(crow=1 - up + down, crow_kind="hop" if aloft or ready else "sit", crow_hop=3.0 if aloft else 0.0,
             crow_flap=math.sin(2 * math.pi * t / 0.15) if aloft else 0.0, crow_face=-1 if 1.95 < t < 3.45 else 1)
    p["brim"] += 6 * bump(t, 4.22, 0.05, 0.0, 0.25) - 4 * bump(t, 1.22, 0.05, 0.0, 0.2)     # the brim dips as it lands
    if 2.0 < t < 2.6:
        p.update(crow_kind="peck", crow_look=-0.6)
    elif 2.6 <= t < 3.15:
        p.update(crow_kind="caw")
    look_up = bump(t, 1.9, 0.3, 1.3, 0.3)
    if look_up > 0:
        p.update(look=(-0.3 * look_up, -1.0 * look_up), tilt=p["tilt"] - 4 * look_up, nod=-2 * look_up)
        if 2.7 < t < 3.35:
            p.update(eyes="happy", mouth="grin")
    # The straw that slips out of his sleeve.
    if 4.8 <= t < 5.32:
        k = ramp(t, 4.8, 5.32)
        front.append(lambda cv, sx=-41 - 9 * k + 4 * math.sin(k * 9), sy=-72 + 22 * k * k, a=40 + 80 * k: chaff(cv, sx, sy, a))
    if 4.8 <= t < 6.3:
        seen = smooth(t, 5.4, 5.9)
        p.update(look=(lerp(-0.7, 0.2, seen), lerp(0.9, 0.7, seen)), mouth="o" if t < 5.6 else "smile")
    if 5.05 <= t < 7.0:
        grab, tuck, home = smooth(t, 5.05, 5.32), smooth(t, 5.45, 5.95), smooth(t, 6.4, 7.0)
        arm = swing(swing(swing(F_HIP, (104.0, 55.0, 1), grab), F_COLLAR, tuck), F_HIP, home)
        pat = 3 * bump(t, 6.0, 0.07, 0.03, 0.1)
        arms(p, (arm[0], arm[1] - pat, arm[2]))
        p.update(front_grip="fist" if t < 6.25 else "round")
        if 5.32 <= t < 6.1:
            hx, hy = hand_of(p)
            front.append(lambda cv, hx=hx, hy=hy, a=-60 + 80 * tuck: chaff(cv, hx + 3, hy - 9, a, 12))
        if 6.1 <= t < 6.9:
            p.update(eyes="happy", mouth="grin", look=(0.0, 0.0))
    p["front"] = tuple(front)
    return p


def walk(t, period=0.5):
    """A loose, floppy walk: big swinging arms, bouncy knees, the hat flapping, his crow
    riding the brim."""
    w = 2 * math.pi * t / period
    c = math.cos(w)
    p = dict(feet=walk_feet(t, period), toes=(1, 1), crouch=2.0, y=-3.5 * math.sin(w) ** 2, lean=4 + 1.5 * math.sin(2 * w),
             tilt=-2.5 * math.sin(w), nod=1.5 * math.sin(2 * w + 0.6), back_front=False,
             straw=6 * math.sin(2 * w), rope=-5 + 3 * math.sin(2 * w), twine=3 * math.sin(2 * w),
             eyes="open", mouth="smile", crow=1.0, crow_kind="sit", crow_hop=1.5 * abs(math.sin(w + 0.5)), crow_look=0.3 * math.sin(w))
    return arms(p, (97 + 16 * c, 53 - 3 * abs(c), 1), (85 - 16 * c, 52 - 3 * abs(c), 1))


def swinging_feet(t, period=1.2):
    """Sitting, his feet dangling, kicking out one and then the other."""
    w = 2 * math.pi * t / period
    (fx, fy), (bx, by) = SEAT["feet"]
    a, b = max(0.0, math.sin(w)), max(0.0, -math.sin(w))
    return ((fx - 5 * a + 2 * b, fy - 7 * a), (bx + 5 * b - 2 * a, by - 7 * b))


F_PERCH = (186.0, 42.0, -1)              # his hand held out for the crow (sitting)


def sitting(t):
    """Sat on his hay bale, swinging his feet. His crow flies down from his hat onto his hand;
    they look at each other, it chirps, he laughs, a heart; and it flies back up."""
    p = dict(SEAT, feet=swinging_feet(t), eyes=blink(t, (0.6, 5.6)) or "open", mouth="smile",
             straw=3 * wave(t, 3.0), rope=2 * wave(t, 3.0), brim=1.5 * wave(t, 2.0), tilt=1.5 * wave(t, 6.0),
             back=(lambda cv: hay_bale(cv),))
    front = []
    out = smooth(t, 1.0, 1.4) * (1 - smooth(t, 4.4, 4.95))
    arms(p, swing(F_LAP, F_PERCH, out), B_LAP)
    if out > 0.5:
        p["front_grip"] = "open"
    hx, hy = hand_of(p)
    perch = (hx - 2, hy - 9)
    home = where(p, *crow_perch(1.0))
    if 1.2 <= t < 1.9:                          # down to his hand
        x, y = arc_path(home, perch, smooth(t, 1.2, 1.9), 30)
        front.append(lambda cv, x=x, y=y: crow(cv, x, y + 11 * (1 - smooth(t, 1.7, 1.9)), 1.0, "fly", -1, math.sin(2 * math.pi * t / 0.2)))
        p.update(crow=None, look=(-0.6, -0.6 + 0.5 * smooth(t, 1.2, 1.9)))
    elif 1.9 <= t < 4.3:                        # on his hand
        hop = 6 * bump(t, 3.5, 0.1, 0.0, 0.12) + 6 * bump(t, 3.75, 0.1, 0.0, 0.12)
        kind = "caw" if 2.4 < t < 2.8 else ("hop" if hop > 0.5 or t < 2.0 else "sit")
        front.append(lambda cv, kind=kind, hop=hop: crow(cv, perch[0], perch[1], 1.0, kind, 1, 0.0, 0.4, hop))
        p.update(crow=None, look=(-0.9, 0.1), tilt=-5)
        if 2.6 < t < 3.4:
            p.update(eyes="happy", mouth="grin")
    elif 4.3 <= t < 5.0:                        # back up to his hat
        u = smooth(t, 4.3, 5.0)
        x, y = arc_path(perch, home, u, 44)
        front.append(lambda cv, x=x, y=y: crow(cv, x, y + 11 * (1 - smooth(t, 4.3, 4.45)) * (1 - smooth(t, 4.85, 5.0)), 1.0, "fly", 1,
                                               math.sin(2 * math.pi * t / 0.2)))
        p.update(crow=None, look=(0.3 * u, -0.9 * (1 - smooth(t, 4.7, 5.0))))
    else:
        p.update(crow=1.0, crow_kind="hop" if 5.0 <= t < 5.12 else "sit")
    p["brim"] += 5 * bump(t, 5.0, 0.04, 0.0, 0.25) - 3 * bump(t, 1.2, 0.04, 0.0, 0.2)
    love = bump(t, 3.2, 0.15, 0.6, 0.25)
    if love > 0:
        front.append(lambda cv, a=love: heart(cv, perch[0] + 26, perch[1] - 44 - 30 * ramp(t, 3.2, 4.2), 9 * (0.6 + 0.4 * a), a))
    p["front"] = tuple(front)
    return p


def asleep(t):
    """Asleep on his hay bale, his hat pulled down over his eyes and his crow asleep on its
    brim. The app adds the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    p = dict(SEAT, feet=((-27.0, -6.0), (29.0, -6.0 - 1.0 * breath)), hat_off=1.0, eyes="closed", mouth=("smile", 0.15 + 0.75 * breath),
             nod=2 + 2.5 * breath, tilt=7.0 + 1.0 * breath, lean=-2.0, straw=3 * breath + 1.5 * wave(t, 2.0, 0.2),
             brim=2.0 * wave(t, 4.0, 0.12), twine=2 * wave(t, 4.0, 0.3), crow=1.0, crow_kind="sleep", crow_hop=1.2 * wave(t, 2.0, 0.4),
             back=(lambda cv: hay_bale(cv),))
    return arms(p, (F_LAP[0], F_LAP[1] - 1.5 * breath, 1), (B_LAP[0], B_LAP[1] - 1.0 * breath, -1))


SHAKEN = [dict(t0=0.14 + 0.5 * (i % 2) + 0.035 * (i // 2), vx=(-1 if i % 2 == 0 else 1) * (18 + 50 * rnd(i, 80)), vy=-70 - 60 * rnd(i, 81),
               spin=(rnd(i, 82) - 0.5) * 1400) for i in range(10)]


def dance(t):
    """The clip shown during every built-in dance move (Hay Shake): a floppy hop on every beat,
    one arm flung up and shaken and then the other, hay flying from the cuff, his crow hopping
    along on the brim."""
    w = 2 * math.pi * t
    s = math.sin(w)
    hop = s * s
    up_f, up_b = smooth(max(0.0, s), 0.0, 0.9), smooth(max(0.0, -s), 0.0, 0.9)
    shake = 5 * math.sin(6 * w)                 # the raised hand shakes
    p = dict(y=-12 * hop, squash=0.06 * (1 - hop) ** 6 - 0.03 * hop, lean=5 * s, tilt=-6 * s, x=3 * s,
             eyes="happy", mouth="grin",
             feet=((-18 + 4 * math.cos(2 * w), -7 * max(0.0, s)), (20 - 4 * math.cos(2 * w), -7 * max(0.0, -s))),
             straw=8 * math.sin(2 * w), rope=5 * s, twine=4 * math.sin(2 * w),
             crow=1.0, crow_kind="hop", crow_hop=7 * abs(math.sin(w + 0.6)), crow_flap=0.5 * math.sin(4 * w))
    f, b = swing(F_HIP, F_UP, up_f), swing(B_HIP, B_UP, up_b)
    arms(p, (f[0] + shake * up_f, f[1], f[2]), (b[0] + shake * up_b, b[1], b[2]))
    if up_f > 0.5:
        p["front_grip"] = "open"
    if up_b > 0.5:
        p["back_grip"] = "open"
    front = []
    for i, c in enumerate(SHAKEN):              # hay shaken out of the raised cuff
        tau = (t - c["t0"]) % 1.0
        if tau < 0.42:
            ox, oy = (-76.0, -166.0) if i % 2 == 0 else (78.0, -168.0)
            front.append(lambda cv, x=ox + c["vx"] * tau, y=oy + c["vy"] * tau + 420 * tau * tau, a=c["spin"] * tau, k=1 - (tau / 0.42) ** 2:
                         chaff(cv, x, y, a, 10, k))
    p["front"] = tuple(front)
    return p


# ---- Hoedown: a knee-slapping barn dance
def hoedown(t):
    """Hoedown, eight beats: hands on hips and a heel kick to each side; a slap on each knee;
    a clap; a heel click in the air; a quick turn about; and a fist in the air as his hat
    pops up: yee-haw!"""
    beat = t / 0.5
    k, f = int(beat) % 8, beat - int(beat)
    hop = math.sin(math.pi * f)
    p = dict(eyes="happy", mouth="grin", front_grip="fist", back_grip="fist", y=-7 * hop, squash=0.05 * (1 - hop) ** 5 - 0.02 * hop,
             straw=6 * math.sin(2 * math.pi * beat), rope=4 * math.sin(math.pi * beat),
             crow=1.0, crow_kind="hop", crow_hop=5 * math.sin(math.pi * ((beat + 0.3) % 1.0)))
    fa, ba = F_HIP, B_HIP
    front, back = [], []
    if k in (0, 1):                               # a heel kick out to each side
        kick = math.sin(math.pi * f) ** 0.8
        if k == 0:
            p["feet"] = ((-18 - 24 * kick, -11 * kick), (20, 0))
        else:
            p["feet"] = ((-18, 0), (20 + 24 * kick, -11 * kick))
        p.update(lean=(4 if k == 0 else -4) * kick, tilt=(-5 if k == 0 else 5) * kick)
    elif k in (2, 3):                             # a slap on each knee
        lift = math.sin(math.pi * f)
        if k == 2:
            p["feet"] = ((-15, -25 * lift), (20, 0))
            fa = swing(F_HIP, (118.0, 53.0, 1), smooth(f, 0.1, 0.5) * (1 - smooth(f, 0.6, 0.95)))
            p.update(front_grip="open", lean=-3 * lift)
            slap = (-44.0, -56.0)
        else:
            p["feet"] = ((-18, 0), (17, -25 * lift))
            ba = swing(B_HIP, (62.0, 53.0, -1), smooth(f, 0.1, 0.5) * (1 - smooth(f, 0.6, 0.95)))
            p.update(back_grip="open", lean=3 * lift)
            slap = (46.0, -56.0)
        p["y"] = -4 * lift
        if 0.45 < f < 0.85:
            front.append(lambda cv, s=slap, a=1 - ramp(f, 0.45, 0.85): sparkles(cv, ((s[0] - 12, s[1] - 12), (s[0] + 12, s[1] - 6)), 6, a,
                                                                                (255, 250, 220)))
    elif k == 4:                                  # a clap: hands apart, together, and a crouch for the jump
        apart, meet = bump(f, 0.0, 0.18, 0.0, 0.2), smooth(f, 0.22, 0.42) * (1 - smooth(f, 0.6, 0.9))
        fa = swing(swing(F_HIP, (150.0, 46.0, 1), apart), F_CLAP, meet)
        ba = swing(swing(B_HIP, (30.0, 46.0, -1), apart), B_CLAP, meet)
        down = smooth(f, 0.7, 1.0)
        p.update(front_grip="open", back_grip="open", y=-6 * hop * (1 - down), crouch=7 * down, squash=0.05 * down)
        if 0.42 < f < 0.82:
            front.append(lambda cv, a=1 - ramp(f, 0.42, 0.82), r=14 + 22 * ramp(f, 0.42, 0.82): sparkles(
                cv, [(3 + r * math.cos(q), -102 + 0.7 * r * math.sin(q)) for q in (0.6, 2.4, 4.4)], 7, a, (255, 250, 220)))
        p["crow_flap"] = math.sin(2 * math.pi * t / 0.15) * meet
    elif k == 5:                                  # a heel click in the air
        up = math.sin(math.pi * f)
        air = smooth(f, 0.05, 0.3) * (1 - smooth(f, 0.7, 0.95))
        p.update(y=-30 * up, squash=-0.06 * up + 0.07 * (1 - smooth(f, 0.0, 0.12)), crouch=7 * (1 - smooth(f, 0.0, 0.15)),
                 feet=((-18 + 20 * air, -5 * air), (20 + 2 * air, -12 * air)), toes=(1, 1) if air > 0.3 else (-1, 1),
                 lean=-7 * air, tilt=4 * air, front_grip="open", back_grip="open")
        fa, ba = swing(F_HIP, F_WIDE, air), swing(B_HIP, B_WIDE, air)
        if 0.35 < f < 0.75:
            front.append(lambda cv, a=1 - ramp(f, 0.35, 0.75), y=-30 * up: sparkles(cv, ((16, -8 + y),), 9, a, (255, 236, 140)))
    elif k == 6:                                  # landing, and a quick turn about
        land = 1 - smooth(f, 0.0, 0.2)
        p.update(spin=360 * smooth(f, 0.12, 0.88), y=-10 * math.sin(math.pi * ramp(f, 0.1, 0.9)), squash=0.09 * land, crouch=6 * land)
        fa, ba = swing(F_HIP, (130.0, 50.0, 1), math.sin(math.pi * f)), swing(B_HIP, (50.0, 50.0, -1), math.sin(math.pi * f))
    else:                                         # a fist in the air, and his hat pops up: yee-haw!
        pump = math.sin(math.pi * min(1.0, f * 1.1)) ** 0.7
        pop = math.sin(math.pi * ramp(f, 0.1, 0.8))
        fa = swing(F_HIP, (262.0, 55.0, -1), pump)
        p.update(hat_lift=30 * pop, hat_tip=-0.4 * pop, y=-8 * pump, squash=-0.04 * pump, lean=-3 * pump,
                 crow_kind="caw" if pop > 0.3 else "sit", crow_hop=10 * pop, crow_flap=0.9 * pop * math.sin(t * 40), mouth="open")
        if f > 0.15:
            front.append(lambda cv, a=bump(f, 0.15, 0.15, 0.35, 0.3): sparkles(cv, ((-118, -236), (122, -262), (-84, -130), (100, -150)),
                                                                               8, a, (255, 236, 140)))
    arms(p, fa, ba)
    # Dust where a foot comes down.
    if k in (0, 1, 2, 3) and f > 0.85:
        fx = p["feet"][0][0] - 8 if k in (0, 2) else p["feet"][1][0] + 8
        back.append(lambda cv, fx=fx, a=1 - ramp(f, 0.85, 1.0): dust(cv, fx, -6, 10, a * 0.9, seed=k))
    if k == 6 and f < 0.3:
        for side in (-1, 1):
            back.append(lambda cv, side=side, a=1 - ramp(f, 0.0, 0.3): dust(cv, side * (34 + 30 * f), -6, 9 + 12 * f, a * 0.9, seed=5 + side))
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


# ---- Straw Storm: windmill arms, a burst of straw, and stuffing it all back in
CHAFF = [dict(t0=0.6 + 0.1 * (i % 9) if i < 9 else 1.5, ang=rnd(i, 40) * 360, speed=110 + 120 * rnd(i, 41),
              spin=(rnd(i, 42) - 0.5) * 900, rest=-4 - 6 * rnd(i, 43), home=(-8 + 24 * rnd(i, 44), -126 + 6 * rnd(i, 45)))
         for i in range(30)]
BURST = (3.0, -124.0)                             # his collar, where the straw bursts out


def chaff_at(i, t, origin):
    """Where loose straw number i is at time t of Straw Storm (or None): flung out, drifting
    down, lying on the floor, and swept back into his collar."""
    c = CHAFF[i]
    if t < c["t0"]:
        return None
    tau = t - c["t0"]
    a = math.radians(c["ang"])
    ox, oy = origin
    x = ox + math.cos(a) * c["speed"] * min(tau, 0.45) + 8 * math.sin(tau * 6 + i)
    y = oy - abs(math.sin(a)) * c["speed"] * 0.6 * min(tau, 0.45) + 140 * max(0.0, tau - 0.15) ** 2
    y = min(y, c["rest"])
    angle = c["ang"] + c["spin"] * min(tau, 0.9)
    back = smooth(t, 2.55 + 0.012 * i, 3.15 + 0.012 * i)
    if back > 0:
        hx, hy = c["home"]
        x = lerp(x, hx, back) + 30 * math.sin(math.pi * back) * (1 if i % 2 else -1)
        y = lerp(y, hy, back) - 40 * math.sin(math.pi * back)
        angle = lerp(angle, -90, back)
        if back >= 1:
            return None
    return x, y, angle


def straw_storm(t):
    """Straw Storm, eight beats: windmill arms, faster and faster, straw flying from his cuffs;
    a burst, and he slumps, half his stuffing gone, his button eyes spinning; he gathers it
    all up and stuffs it back into his collar, and is himself again: ta-da! (held for a
    moment: see `hold` in prepare())."""
    frame = round(t * 20)
    p = dict(eyes="happy", mouth="grin", crow=1.0, crow_kind="sit", hold=frame in (72, 73, 76), arms_behind=t < 1.66)
    front, back = [], []
    fa, ba = F_HIP, B_REST
    if t < 1.5:                                    # the windmill: two turns, the second much faster
        wind = smooth(t, 0.0, 0.3)
        theta = 360 * (0.5 * t + (1.25 / 2.25) * t * t)
        fa = (F_HIP[0] + theta, lerp(F_HIP[1], 54.0, wind), 1)
        ba = (B_REST[0] + theta + 180 * wind, lerp(B_REST[1], 54.0, wind), -1)
        s = math.sin(math.radians(theta))
        p.update(lean=5 * s * wind, tilt=-5 * s * wind, y=-3 * abs(s) * wind, x=3 * s * wind, straw=10 * math.sin(math.radians(theta * 2)),
                 rope=6 * s, eyes="squint" if t > 1.0 else "happy", mouth="grin" if t < 1.0 else "open",
                 crow_kind="hop" if t > 0.5 else "sit", crow_hop=3 * abs(s) * wind, crow_flap=0.6 * s * smooth(t, 0.6, 1.2))
    slump = smooth(t, 1.5, 1.68) * (1 - smooth(t, 2.65, 3.25))
    if 1.5 <= t < 3.4:
        wob = math.sin(2 * math.pi * t / 0.7) * smooth(t, 1.6, 1.9) * (1 - smooth(t, 2.4, 2.7))
        p.update(squash=0.13 * slump - 0.05 * bump(t, 3.1, 0.12, 0.0, 0.2) - 0.06 * bump(t, 1.5, 0.05, 0.0, 0.1), crouch=9 * slump,
                 lean=7 * wob, tilt=10 * wob + 6 * slump, nod=5 * slump,
                 eyes="spiral" if slump > 0.6 and t < 2.65 else "wide", mouth="wavy" if t < 2.65 else "o", straw=-6 * slump)
        limp = smooth(t, 1.5, 1.75)
        fa = swing((90.0, 54.0, 1), (100.0 + 8 * wob, 55.0, 1), limp)
        ba = swing((263.0, 54.0, -1), (444.0 + 8 * wob, 55.0, -1), limp)
        if t > 2.55:                               # gathering it up: hands at his collar
            g = smooth(t, 2.55, 2.9) * (1 - smooth(t, 3.2, 3.4))
            pat = 4 * math.sin(2 * math.pi * t / 0.22) * smooth(t, 2.85, 3.0) * (1 - smooth(t, 3.15, 3.3))
            fa = swing((100.0, 55.0, 1), (F_COLLAR[0], F_COLLAR[1] + pat, 1), g)
            ba = swing((84.0, 55.0, -1), (B_COLLAR[0], B_COLLAR[1] - pat, -1), g)
            p.update(front_grip="fist", back_grip="fist")
    if t >= 3.4:                                   # ta-da!
        u = key(t, (3.4, 0.0), (3.55, 1.0), (3.65, 1.0), (3.7, 0.94), (3.75, 0.9), (3.8, 0.9), (4.0, 0.0))
        if t < 3.6:                                # up from where his hands were, and afterwards down to his hip
            fa, ba = swing((100.0, 55.0, 1), (215.0, 54.0, -1), u), swing((84.0, 55.0, -1), (-35.0, 54.0, 1), u)
        else:
            fa, ba = swing(F_HIP, (215.0, 54.0, -1), u), swing(B_REST, (-35.0, 54.0, 1), u)
        p.update(front_grip="open", back_grip="open", eyes="happy", mouth="grin", y=-5 * bump(t, 3.4, 0.1, 0.0, 0.1),
                 squash=-0.04 * bump(t, 3.42, 0.1, 0.0, 0.15), tilt=-3 * u)
        shine = key(t, (3.4, 0.0), (3.55, 1.0), (3.7, 0.85), (3.8, 0.7), (4.0, 0.0))
        front.append(lambda cv, a=shine, grow=0.7 + 0.3 * u: sparkles(cv, ((-118 * grow, -150), (126 * grow, -172), (-96 * grow, -262),
                                                                           (112 * grow, -276)), 9, a))
    arms(p, fa, ba)
    # The crow: off the hat at the burst, round in a fright, and back.
    home = where(p, *crow_perch(1.0))
    if 1.5 <= t < 2.9:
        u = smooth(t, 1.5, 2.9)
        x = home[0] + 60 * math.sin(math.pi * u) * math.cos(3 * math.pi * u) - 30 * math.sin(math.pi * u)
        y = home[1] - 16 * (1 - abs(2 * u - 1) ** 3) - 70 * math.sin(math.pi * u)
        face = 1 if math.cos(3 * math.pi * u) < 0 else -1
        front.append(lambda cv, x=x, y=y, f=face: crow(cv, x, y + 11, 1.0, "fly", f, math.sin(2 * math.pi * t / 0.16)))
        p["crow"] = None
    elif 2.9 <= t < 3.05:
        p.update(crow_kind="hop")
    # The straw: from his cuffs while he spins, then the burst from his collar.
    for i in range(len(CHAFF)):
        origin = BURST if i >= 9 else ((-70.0, -100.0) if i % 2 else (74.0, -104.0))
        at = chaff_at(i, t, origin)
        if at is not None:
            x, y, angle = at
            (front if i % 3 else back).append(lambda cv, x=x, y=y, angle=angle: chaff(cv, x, y, angle, 11))
    if 1.48 <= t < 1.75:
        front.append(lambda cv, a=1 - smooth(t, 1.56, 1.75), r=22 + 20 * smooth(t, 1.48, 1.6): magic_puff(cv, BURST[0], BURST[1], r, a, seed=3))
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


# ---- Harvest Moon: a waltz with a pumpkin under the moon
LEAVES = [dict(phase=rnd(i, 50), r=96 + 60 * rnd(i, 51), h=-60 - 210 * rnd(i, 52), speed=0.12 + 0.08 * rnd(i, 53),
               size=9 + 5 * rnd(i, 54), colour=AUTUMN[i % 4]) for i in range(11)]
F_HOLD, B_HOLD = (43.0, 48.0, 1), (58.0, 38.0, -1)   # his hands, holding the pumpkin in front of him
PUMPKIN_HELD = (28.0, -62.0)                         # where it sits, held (the middle of its bottom)


def harvest_moon(t):
    """Harvest Moon, ten seconds: the big orange moon rises and leaves start to swirl. He
    holds out his hands, a pumpkin pops into them, and it lights up with a friendly face. He
    waltzes with it, twirls, throws it up and catches it while his crow flies loops round
    him; then it bursts into leaves, he bows to the moon, and the moon goes down."""
    sway0 = wave(t, 5.0)
    p = dict(mouth="smile", crow=1.0, crow_kind="sit", lean=1.0 * sway0, tilt=1.5 * wave(t, 5.0, -0.1), brim=2 * wave(t, 2.5),
             straw=4 * wave(t, 2.5))
    front, back = [], []
    fa, ba = F_HIP, B_REST
    sky = smooth(t, 0.0, 1.2) * (1 - smooth(t, 8.9, 9.8))
    back.append(lambda cv, a=sky, rise=smooth(t, 0.0, 1.4) - smooth(t, 8.9, 9.9): moon(cv, -122, -236 - 104 * rise, 54, a))
    # Leaves swirling round him.
    swirl = smooth(t, 0.6, 1.6) * (1 - smooth(t, 8.6, 9.6))
    for i, lf in enumerate(LEAVES):
        a = 2 * math.pi * (lf["phase"] + lf["speed"] * t)
        x, y = lf["r"] * math.cos(a), lf["h"] + 30 * math.sin(a * 2) + 10 * math.sin(t * 2 + i)
        item = (lambda cv, x=x, y=y, lf=lf, i=i: maple_leaf(cv, x, y, lf["size"], 200 * t + 50 * i, lf["colour"], swirl))
        if swirl > 0:
            (front if math.sin(a) > 0 else back).append(item)
    # Looking up at the moon.
    wonder = bump(t, 0.3, 0.4, 0.6, 0.3)
    if wonder > 0:
        p.update(look=(-0.8 * wonder, -1.0 * wonder), tilt=p["tilt"] - 6 * wonder, eyes="sparkle", mouth="o",
                 crow_look=-1.0, crow_face=-1 if 0.5 < t < 1.4 else 1)
    # Hands out, and the pumpkin pops in.
    hold = smooth(t, 1.2, 1.55) * (1 - smooth(t, 8.3, 8.6))
    size = 0.0
    if hold > 0:
        fa, ba = swing(F_HIP, F_HOLD, hold), swing(B_REST, B_HOLD, hold)
        p.update(front_grip="hold", back_grip="hold")
        size = smooth(t, 1.45, 1.75) + 0.14 * bump(t, 1.75, 0.08, 0.0, 0.15)
    lit = smooth(t, 1.95, 2.3)
    if 1.35 <= t < 1.8:
        front.append(lambda cv, a=1 - smooth(t, 1.55, 1.8), r=18 + 16 * smooth(t, 1.35, 1.5): magic_puff(cv, 28, -82, r, a, seed=5))
    if 1.95 <= t < 2.6:
        front.append(lambda cv, a=bump(t, 1.95, 0.15, 0.2, 0.3): sparkles(cv, ((-6, -112), (62, -120), (30, -138)), 7, a, (255, 240, 180)))
        p.update(eyes="happy", mouth="grin")
    # The waltz: one-two-three, swaying, and a twirl.
    waltz = smooth(t, 2.4, 2.8) * (1 - smooth(t, 6.3, 6.6))
    if waltz > 0:
        beat = (t - 2.4) / 0.5
        f = beat - int(beat)
        sway = math.sin(math.pi * (t - 2.4) / 1.5)
        step = int(beat) % 3
        lift = math.sin(math.pi * f) * (1 if step == 0 else 0.5)
        p.update(lean=6 * sway * waltz, tilt=-5 * sway * waltz, x=8 * sway * waltz, y=-5 * lift * waltz,
                 squash=0.03 * waltz * (1 - math.sin(math.pi * f)) ** 4, eyes="happy" if 3.0 < t < 6.0 else "open",
                 feet=((-18 + 8 * sway * waltz, -7 * lift * waltz * (step != 1)), (20 + 8 * sway * waltz, -7 * lift * waltz * (step == 1))),
                 spin=360 * smooth(t, 4.15, 4.95), straw=6 * sway, rope=5 * sway)
    # Thrown up while he twirls, and caught.
    toss = 0.0
    if 6.4 <= t < 7.7:
        toss = math.sin(math.pi * ramp(t, 6.56, 7.4)) if 6.56 <= t < 7.4 else 0.0
        dip = bump(t, 6.4, 0.12, 0.0, 0.1) + bump(t, 7.38, 0.08, 0.0, 0.2)
        reach = smooth(t, 6.52, 6.68) * (1 - smooth(t, 7.25, 7.42))
        p.update(crouch=7 * dip, squash=0.05 * dip - 0.04 * reach, y=-7 * reach, spin=360 * smooth(t, 6.7, 7.2),
                 eyes="wide" if 6.6 < t < 7.35 else "happy", mouth="o" if 6.6 < t < 7.35 else "grin", look=(0.2, -1.0 * toss))
        # (An underarm throw: his hands swing down and out to the sides, so his face stays in view.)
        fa, ba = swing(F_HOLD, (222.0, 54.0, -1), reach), swing(B_HOLD, (-42.0, 54.0, 1), reach)
        if reach > 0.3:
            p.update(front_grip="open", back_grip="open")
    px, py = PUMPKIN_HELD[0] - 10 * toss, PUMPKIN_HELD[1] - 280 * toss
    if size > 0 and 6.56 <= t < 7.4:
        front.append(lambda cv, px=px, py=py, s=size, sp=360 * ramp(t, 6.56, 7.4): pumpkin(cv, px, py, 22, lit, s, sp))
    elif size > 0:
        p["held"] = (lambda cv, px=px, py=py - (p.get("crouch", 0.0) * -0.85), s=size: pumpkin(cv, px, py, 22, lit, s))
    # Into a swirl of leaves.
    if 8.3 <= t < 8.9:
        u = ramp(t, 8.3, 8.9)
        front.append(lambda cv, r=22 + 30 * u, a=1 - u: magic_puff(cv, 28, -82, r, a, seed=8))
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.3
            front.append(lambda cv, a=a, k=k, u=u: maple_leaf(cv, 28 + 90 * u * math.cos(a), -82 + 70 * u * math.sin(a) - 20 * u,
                                                             10, 300 * u + 40 * k, AUTUMN[k % 4], 1 - u ** 2))
    # A bow to the moon (it is behind him, so he turns to it): one hand on his belly, the other out.
    bow = bump(t, 8.75, 0.35, 0.4, 0.4)
    turned = smooth(t, 8.6, 8.8) * (1 - smooth(t, 9.6, 9.8))
    if turned > 0:
        p.update(spin=180 * turned, hat_tip=bow, lean=-11 * bow, nod=4 * bow, crouch=4 * bow, eyes="happy" if bow > 0.3 else "open")
        fa, ba = swing(F_HIP, (60.0, 40.0, 1), bow), swing(B_REST, (10.0, 53.0, -1), bow)
        if bow > 0.4:
            p["back_grip"] = "open"
    arms(p, fa, ba)
    # The crow: off the hat, twice round him, and home again.
    if 2.6 <= t < 6.4:
        u = (t - 2.6) / 3.8
        a = 2 * math.pi * 2 * smooth(u, 0.0, 1.0)
        home = where(p, *crow_perch(1.0))
        x = 120 * math.sin(a)
        y = -196 - 64 * math.cos(a)
        x, y = between(home, (x, y), smooth(u, 0.0, 0.14))
        if u > 0.86:
            x, y = between((x, y), home, smooth(u, 0.86, 1.0))
        face = 1 if math.cos(a) > 0 else -1
        tucked = 11 * smooth(u, 0.0, 0.06) * (1 - smooth(u, 0.94, 1.0))
        item = (lambda cv, x=x, y=y, f=face: crow(cv, x, y + tucked, 1.0, "fly", f, math.sin(2 * math.pi * t / 0.2)))
        (back if math.cos(a) < -0.2 and 0.15 < u < 0.85 else front).append(item)
        p["crow"] = None
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


def carried(t):
    """Picked up: floppy as a rag, arms and legs dangling and swinging, straw falling out of
    his boots, his crow flapping in alarm."""
    w = 2 * math.pi * t / 0.4
    s = math.sin(w)
    front = []
    for k in range(2):
        u = ((t / 0.4) + k * 0.5) % 1.0
        front.append(lambda cv, u=u, k=k: chaff(cv, (-20 if k else 24) + 5 * math.sin(u * 7), -8 + 16 * u, 70 + 160 * u, 10, 1 - u * u))
    p = dict(eyes="wide", mouth="wavy", lean=5 * s, tilt=-7 * math.sin(w + 0.7), squash=-0.03,
             feet=((-17 + 8 * math.sin(w - 0.6), -2.5 - 1.5 * max(0.0, s)), (19 + 8 * math.sin(w - 0.9), -2.0 - 1.5 * max(0.0, -s))),
             straw=8 * s, rope=6 * s, twine=4 * s, brim=5 * s,
             crow=1.0, crow_kind="caw", crow_flap=math.sin(2 * w), crow_hop=7 + 3 * math.sin(2 * w), front=tuple(front))
    return arms(p, (104 + 12 * math.sin(w + 0.4), 54.0, 1), (78 + 12 * math.sin(w + 0.4), 54.0, -1))


def falling(t):
    """Dropping through the air: arms up, his hat lifting off his head, straw blown up, his
    crow flapping to keep up."""
    w = 2 * math.pi * t / 0.24
    s = math.sin(w)
    p = dict(eyes="wide", mouth="o", squash=-0.05, front_grip="open", back_grip="open",
             feet=((-35, -9 - 2 * s), (37, -6 + 2 * s)), hat_lift=13 + 3 * s, brim=-12 + 2 * s, straw=-10 + 3 * s,
             rope=-4 * s, twine=3 * s, crow=1.0, crow_kind="fly", crow_flap=s, crow_hop=12 + 4 * s)
    return arms(p, (238 + 5 * s, 54.0, -1), (-58 - 5 * s, 54.0, 1))


# ---- Fishing: the app draws the rod, the line, the float, the pond and the catch
# Where his mittens hold the rod (units, from his feet, in the scene): the app draws it from
# there, so they stay on it in every frame, whatever the rest of him does.
FISH_GRIP = (22.0, -99.0)                 # waiting for a bite: in front of his belly
REEL_GRIP = (13.0, -82.0)                 # reeling in: lower, braced at his rope belt, so that the
#                                           steeper rod passes clear of his big head


def planted(p, feet):
    """His feet (front, back) on these spots of the floor, however he leans: a boot tipped with
    him rests on the lower end of its sole, so it does not sink into the floor."""
    q = {**BASE, **p}
    s = math.sin(math.radians(q["lean"]))
    out = []
    for (x, y), toe in zip(feet, q["toes"]):
        lift = max(0.0, -13.0 * s * toe, 26.0 * s * toe)
        out.append(own_point(q, x, y - lift))
    return tuple(out)


def fish_hold(t):
    """Fishing: standing at the water with both mittens round the rod, waiting for a bite. He
    breathes slowly, watches the float with a little smile and blinks; his crow peers down at
    the water from the brim."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)          # in, and out again
    p = dict(squash=0.012 * (0.5 - breath), lean=0.6 * wave(t, 4.0, 0.1), tilt=4.0 + 1.2 * wave(t, 4.0, -0.15),
             nod=1.0 - 2.0 * breath, look=(0.6, 0.6), eyes=blink(t, (1.1, 3.0)) or "open", mouth="smile",
             front_grip="hold", back_grip="hold",
             straw=3 * wave(t, 2.0), brim=1.5 * wave(t, 4.0, 0.2), rope=1.5 * wave(t, 4.0), twine=1.5 * wave(t, 2.0, 0.3),
             crow=1.0, crow_kind="sit", crow_face=1, crow_look=0.3 * wave(t, 4.0))
    peer = bump(t, 1.6, 0.25, 0.9, 0.25)
    if peer > 0.5:
        p.update(crow_kind="peck", crow_look=0.6 * peer)
    return hands_on(p, FISH_GRIP)


def fish_reel(t):
    """Reeling in a catch: braced, his hips forward and leaning back, his head thrown back, his
    button eyes squeezed shut and his mouth set, heaving on the rod in short tugs. His crow hops
    and flaps on the brim, cheering him on, and caws at the first heave."""
    u = (t / 0.4) % 1.0                                           # two tugs a loop
    tug = smooth(u, 0.0, 0.35) * (1 - smooth(u, 0.45, 1.0))
    p = dict(lean=-6.0 - 2.5 * tug, x=6.0, crouch=3.0 + 1.5 * tug, squash=0.012 * tug, tilt=-8.0 - 2.5 * tug,
             eyes="squint", mouth="flat", front_grip="hold", back_grip="hold",
             straw=-3 - 3 * tug, brim=-2 * tug, rope=-3 * tug, twine=2 * tug,
             crow=1.0, crow_kind="caw" if tug > 0.5 and t < 0.4 else "hop", crow_face=1, crow_hop=4.0 * tug,
             crow_flap=0.6 * math.sin(2 * math.pi * u))
    p["feet"] = planted(p, ((-21.0, 0.0), (21.0, 0.0)))
    return hands_on(p, REEL_GRIP)


def prepare(poses, fps, loops):
    """Follow-through: the hat and its brim, the straw, the rope's ends and the bow at his
    neck trail behind his movements and settle after them. A pose marked `hold` is then made
    the same as the one before it, springs and all: the frame is held."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    for p, a, b in zip(poses, vx, vy):
        turned = (-1 if p.get("flip") else 1) * (1 if math.cos(math.radians(p.get("spin", 0.0))) >= 0 else -1)
        p["_vx"], p["_vy"] = a * turned, b
    springs = {
        "brim": (lambda p, i: p.get("brim", 0.0) - 0.07 * p["_vy"], 2.6, 0.28),
        "straw": (lambda p, i: p.get("straw", 0.0) - 0.08 * p["_vx"] + 0.03 * p["_vy"], 3.2, 0.32),
        "rope": (lambda p, i: p.get("rope", 0.0) - 0.06 * p["_vx"], 2.4, 0.30),
        "twine": (lambda p, i: p.get("twine", 0.0) - 0.05 * p["_vx"] + 0.03 * p["_vy"], 3.6, 0.35),
        "_hat": (lambda p, i: 0.045 * p["_vy"], 3.0, 0.4),      # falling, the hat floats up off his head
    }
    out = art.follow(poses, fps, loops, springs)
    for i, p in enumerate(out):
        p["hat_lift"] = p.get("hat_lift", 0.0) + max(-1.5, p.pop("_hat"))
        if p.get("hold") and i > 0:
            out[i] = out[i - 1]
    return out


CLIPS = {
    # key: name in the Dance move menu, the clip, its length, frames a second, pixels (1: full)
    "idle": (None, idle, 8.0, 10, 1.0),
    "walk": (None, walk, 0.5, 20, 1.0),
    "sit": (None, sitting, 6.0, 12, 1.0),
    "sleep": (None, asleep, 4.0, 10, 1.0),
    "dance": ("Hay Shake", dance, 1.0, 20, 1.0),
    "dance_hoedown": ("Hoedown", hoedown, 4.0, 20, 0.62),
    "dance_straw_storm": ("Straw Storm", straw_storm, 4.0, 20, 0.62),
    "dance_harvest_moon": ("Harvest Moon", harvest_moon, 10.0, 12, 0.58),
    "drag": (None, carried, 0.4, 20, 1.0),
    "fall": (None, falling, 0.24, 25, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 10, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 15, 0.75),
}

SHOWCASE = [
    # The picture in the README (docs/scarecrow.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.3, None),
    ("Hay Shake (every dance move)", "dance", 0.25, (230, 170, 70)),
    ("Hoedown", "dance_hoedown", 3.75, (210, 110, 60)),
    ("Straw Storm", "dance_straw_storm", 1.75, (200, 160, 80)),
    ("Harvest Moon", "dance_harvest_moon", 3.5, (240, 130, 50)),
    ("Sitting with his crow", "sit", 2.9, None),
    ("Napping", "sleep", 2.0, None),
]

STANDING = {"crow": None}                 # what "standing still" means, for his height on screen
TARGET_HEIGHT = 171                       # how tall that is to be, in pixels at 100%
HEIGHT = 197                              # which makes his idle clip (with his crow on top of his hat) this tall: the
#                                           `height` in character.json, which the app's tests and documents rely on


def preview(out, poses, density=1.0, small=False):
    """Draws `poses` side by side, for checking the look: on a dark floor, or (`small`) at
    the size he is on a desktop, on a light and a dark background."""
    frames = [Image.fromarray(render(pz, density), "RGBA") for pz in poses]
    if small:
        k = 0.57 / density
        frames = [f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS) for f in frames]
    width, height = sum(f.width for f in frames), frames[0].height
    page = Image.new("RGBA", (width, height * (2 if small else 1)), (52, 50, 84, 255))
    if small:
        page.paste((236, 238, 242, 255), (0, 0, width, height))
    x = 0
    for f in frames:
        page.alpha_composite(f, (x, 0))
        if small:
            page.alpha_composite(f, (x, height))
        x += f.width
    page.convert("RGB").save(out)
    print(out, page.size)


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "scarecrow.png", SHOWCASE, CLIPS, render, VIEW, STANDING,
                     prepare=prepare)
        return
    if "--preview" in sys.argv:
        args = [a for a in sys.argv[sys.argv.index("--preview") + 1:] if not a.startswith("--")]
        out, rest = args[0], args[1:]
        if rest:                                  # moments of a clip, with its springs
            _, clip, seconds, fps, _ = CLIPS[rest[0]]
            count = max(1, int(round(seconds * fps)))
            sequence = prepare([clip(i / fps) for i in range(count)], fps, True)
            times = [float(a) for a in rest[1:]] or [seconds * i / 8 for i in range(8)]
            poses = [sequence[min(count - 1, int(round(t * fps)))] for t in times]
        else:
            poses = [{}, {"eyes": "happy", "mouth": "grin", "crow_kind": "caw"},
                     {"eyes": "half", "mouth": "o", "tilt": 8, "crow": 0.0, "crow_kind": "peck"}]
        preview(out, poses, 2.0 if "--big" in sys.argv else 1.0, "--small" in sys.argv)
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    made = art.build_pack(PACK, "Scarecrow", CLIPS, render, VIEW, DENSITY, STANDING, TARGET_HEIGHT, prepare=prepare, only=only,
                          sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None,
                          points={"fish_hold": {"grip": FISH_GRIP}, "fish_reel": {"grip": REEL_GRIP}})
    if made["height"] != HEIGHT:
        print(f"note: character.json now says height {made['height']}, not {HEIGHT}: the idle clip has grown or shrunk, "
              f"so change TARGET_HEIGHT to bring it back")


if __name__ == "__main__":
    main()
