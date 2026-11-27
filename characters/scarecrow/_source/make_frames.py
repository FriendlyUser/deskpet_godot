#!/usr/bin/env python3
"""Draws Scarecrow, the friendly scarecrow, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py --showcase      # draws docs/scarecrow.png, the picture in the README
    python3 make_frames.py --preview OUT   # draws a few poses side by side into OUT (a .png)

Scarecrow is an original character made for Buddy Studio Desktop: nothing here starts from a
picture; every frame is drawn by this script, with the drawing tools in tools/chibi_art.py.
His head is a burlap sack, stitched up one side and tied at the neck with twine, with two
odd button eyes (a big navy one and a smaller brown one), little rose patches for cheeks, a
pumpkin-coloured patch of a nose and a stitched smile. He wears a floppy straw hat with a
green band, a sunflower tucked into it and a denim patch on the crown; a patched orange
flannel shirt; blue jeans held up with a knotted rope; old boots; and burlap mittens.
Straw pokes out of his collar, his cuffs and the bottoms of his trousers, and a little crow,
his best friend, rides about on his hat.

Each clip is a function of time that returns a pose; render() draws a pose. The hat brim, the
straw, the rope's ends and the twine at his neck follow his movements on springs.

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
LINE = (66, 40, 40)                       # the outline: a deep warm umber
THREAD = (92, 56, 46)                     # stitches on the burlap
CREAM = (252, 238, 204)                   # stitches on cloth, and the buttons' thread
BURLAP, BURLAP_SHADE, BURLAP_DEEP, BURLAP_LIGHT = (232, 198, 142), (204, 160, 108), (172, 124, 80), (248, 224, 178)
WEAVE = (166, 120, 76)
STRAW, STRAW_DARK, STRAW_LIGHT, STRAW_LINE = (248, 208, 96), (218, 162, 56), (255, 238, 168), (150, 96, 40)
HAT, HAT_SHADE, HAT_LIGHT, HAT_ROW = (242, 200, 104), (210, 156, 66), (255, 232, 160), (196, 140, 58)
BAND, BAND_SHADE, BAND_LIGHT = (70, 128, 88), (46, 92, 62), (120, 176, 120)
PLAID, PLAID_SHADE, PLAID_LIGHT = (222, 104, 60), (176, 68, 46), (246, 152, 100)
PLAID_DARK, PLAID_THIN = (150, 50, 40), (255, 216, 150)
DENIM, DENIM_SHADE, DENIM_LIGHT, DENIM_DARK = (86, 120, 178), (60, 88, 142), (132, 166, 214), (52, 74, 122)
MUSTARD, MUSTARD_SHADE = (236, 178, 64), (204, 138, 44)
ROPE, ROPE_SHADE, ROPE_LIGHT = (214, 172, 112), (170, 126, 78), (240, 210, 156)
TWINE = (186, 132, 78)
BOOT, BOOT_SHADE, BOOT_LIGHT, SOLE = (110, 70, 52), (78, 48, 38), (172, 118, 84), (66, 42, 36)
CHEEK, CHEEK_SHADE = (240, 132, 124), (206, 96, 96)
NOSE, NOSE_SHADE = (246, 146, 62), (212, 104, 40)
NAVY, BROWN_EYE = (50, 60, 108), (104, 62, 50)
WOOD, WOOD_SHADE = (200, 140, 82), (156, 100, 58)
CROW, CROW_SHADE, CROW_SHEEN, CROW_BELLY = (56, 56, 84), (34, 34, 54), (126, 132, 206), (84, 86, 120)
BEAK, BEAK_SHADE = (250, 182, 68), (214, 132, 44)
PETAL, PETAL_SHADE, SEEDS = (255, 206, 52), (238, 160, 32), (122, 72, 40)
LEAF, LEAF_SHADE = (110, 150, 70), (76, 110, 50)
PUMPKIN, PUMPKIN_SHADE, PUMPKIN_LIGHT, PUMPKIN_STEM = (244, 136, 50), (206, 96, 34), (255, 186, 104), (104, 128, 60)
GLOW, GLOW_HOT = (255, 214, 96), (255, 246, 196)
BALE, BALE_SHADE, BALE_LIGHT, BALE_TWINE = (238, 196, 98), (204, 150, 60), (255, 226, 150), (150, 92, 56)
MOON, MOON_SHADE, MOON_GLOW = (255, 204, 120), (240, 162, 84), (255, 196, 120)
AUTUMN = ((236, 112, 44), (214, 64, 44), (246, 186, 60), (190, 86, 40))
HEART, DUST = (240, 96, 112), (226, 206, 170)

# ---------------------------------------------------------------- the figure (units)
# Feet at (0, 0), y downwards. Standing, he is about 290 units tall from his soles to the top
# of his hat (his crow adds 30 more).
HIP_Y = -44.0
THIGH, SHIN = 21.0, 19.0
SHOULDER_Y = -104.0
UPPER, FORE = 23.0, 21.0
NECK = (4.0, -122.0)
HEAD = (8.0, -184.0)

BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,            # the whole figure
    crouch=0.0,                                     # how far the hips drop
    flip=False,                                     # facing left instead
    tilt=0.0, nod=0.0,                              # the head
    eyes="open", look=(0.0, 0.0), mouth="smile",
    front_hand=None, back_hand=None,                # where the hands are (None: hanging)
    front_grip="round", back_grip="round",
    front_elbow=1, back_elbow=1,                    # which way the elbows point (1: back, -1: forward)
    back_front=False,                               # his left arm in front of him
    feet=((-14.0, 0.0), (14.0, 0.0)),               # front foot (his right), back foot
    seated=False,                                   # on his hay bale
    hat_off=0.0,                                    # the hat tipped down over his eyes (asleep)
    hat_lift=0.0,                                   # the hat lifted off his head (falling)
    hat_tip=0.0,                                    # the hat tipped forward in a bow (0 to 1; less than 0 tips it back)
    brim=0.0, straw=0.0, rope=0.0, twine=0.0,       # springy parts (set by the springs)
    crow="crown",                                   # where his crow is on the hat (0 crown .. 1 brim), or None
    crow_kind="sit", crow_face=1, crow_hop=0.0, crow_flap=0.0, crow_look=0.0,
    held=None,                                      # draw(cv): something held in front of him
    front=(), back=(),                              # things in front of and behind him
)

VIEW = (-260.0, -470.0, 520.0, 490.0)               # left, top, width, height of the scene, in units
DENSITY = 1.0                                       # saved pixels per unit


def drop(p):
    """How far the upper body is lowered by a crouch."""
    return p["crouch"] * 0.85


def front_shoulder(p):
    return (-30.0, SHOULDER_Y + drop(p))


def back_shoulder(p):
    return (28.0, SHOULDER_Y - 2 + drop(p))


def hand_rest(side, p):
    """Where a hand hangs when it is not doing anything: a little out from his sides."""
    sx, sy = front_shoulder(p) if side == "front" else back_shoulder(p)
    return (sx - 10, sy + 39) if side == "front" else (sx + 12, sy + 38)


# ---------------------------------------------------------------- stitches, patches and straw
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


def stitches(cv, points, color, spacing=7.0, length=4.0, width=1.5, kind="dash", alpha=1.0):
    """Stitches along a line: dashes along it (a running stitch), ticks across it, or crosses."""
    for (x, y), (ux, uy) in along(points, spacing):
        h = length / 2
        if kind == "dash":
            cv.stroke([(x - ux * h, y - uy * h), (x + ux * h, y + uy * h)], color, width, alpha=alpha)
        elif kind == "tick":
            cv.stroke([(x + uy * h, y - ux * h), (x - uy * h, y + ux * h)], color, width, alpha=alpha)
        else:
            for a in (45, -45):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                vx, vy = ux * c - uy * s, ux * s + uy * c
                cv.stroke([(x - vx * h, y - vy * h), (x + vx * h, y + vy * h)], color, width, alpha=alpha)


def inset(points, k=0.78):
    """The shape shrunk towards its middle (where a patch's stitches run)."""
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in points]


def patch(cv, corners, color, shade=None, stitch=CREAM, plaid=False, within=None, width=2.0):
    """A square patch sewn on: its colour, an outline, and a running stitch round it."""
    pts = spline(corners, n=3)
    m = cv.mask(pts)
    if within is not None:
        m = m & within
    cv.paint(m, color)
    if plaid:
        cv.pattern(m, PLAID_DARK, 7.0, 2.0, angle=0, alpha=0.35)
        cv.pattern(m, PLAID_DARK, 7.0, 2.0, angle=90, alpha=0.35)
    if shade is not None:
        cv.shade(m, shade, depth=3)
    edge = cv.line_mask(pts, width, closed=True)
    cv.paint(edge & within if within is not None else edge, LINE, 0.85)
    st = inset(corners, 0.74)
    stitches(cv, spline(st, n=3) + [spline(st, n=3)[0]], stitch, spacing=5.0, length=2.6, width=1.1, alpha=0.95)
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
    cv.paint(cv.line_mask(pts, 3.6 + 2.4), STRAW_LINE, alpha)
    cv.paint(cv.line_mask(pts, 3.6), STRAW, alpha)


# ---------------------------------------------------------------- drawing the parts
def draw_leg(cv, hip, foot, p, near, sway=0.0):
    """An old boot, a leg in jeans, and straw poking out of the bottom of the trousers."""
    knee, ankle = bend(hip, THIGH, SHIN, (foot[0], foot[1] - 10), outward=-1)
    foot = (ankle[0], ankle[1] + 10)
    # The boot: round-toed and scuffed, with a sole and a lace.
    fx, fy = foot
    boot = spline([(fx - 12, fy - 1), (fx - 12, fy - 14), (fx - 4, fy - 19), (fx + 8, fy - 17), (fx + 12, fy - 11),
                   (fx + 22, fy - 8), (fx + 25, fy - 2), (fx + 18, fy + 1), (fx - 6, fy + 1)], n=6)
    bm = cv.fill(boot, BOOT if near else mix(BOOT, BOOT_SHADE, 0.3), line=LINE, width=3.0)
    cv.shade(bm, BOOT_SHADE, depth=5)
    cv.within(bm, oval(fx + 15, fy - 8, 6.5, 3.0, -14), BOOT_LIGHT, alpha=0.8)
    cv.within(bm, [(fx - 14, fy - 3), (fx + 28, fy - 3), (fx + 28, fy + 3), (fx - 14, fy + 3)], SOLE)
    cv.stroke([(fx - 12, fy - 3), (fx + 24, fy - 3)], LINE, 1.6, alpha=0.8)
    cv.stroke([(fx + 9, fy - 14), (fx + 13, fy - 10)], CREAM, 1.4, alpha=0.8)
    cv.stroke([(fx + 13, fy - 14), (fx + 9, fy - 10)], CREAM, 1.4, alpha=0.8)
    # The leg.
    colour = DENIM if near else mix(DENIM, DENIM_SHADE, 0.35)
    ux, uy = ankle[0] - knee[0], ankle[1] - knee[1]
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    hem = (ankle[0] - ux * 2, ankle[1] - uy * 2)
    art.limb(cv, [hip, knee, hem], 19 if near else 18, colour, LINE, 3.0, 19,
             shade=DENIM_SHADE, light=DENIM_LIGHT if near else None, caps=(False, False))
    stitches(cv, spline([hip, knee, hem], closed=False, n=6), mix(DENIM_LIGHT, CREAM, 0.5), spacing=6.0, length=3.0,
             width=1.0, alpha=0.6)
    # Straw poking out of the bottom of the trousers, over the top of the boot.
    a = math.degrees(math.atan2(uy, ux))
    tuft(cv, hem[0] - uy * 6, hem[1] + ux * 6, a + 52, 46, 12, 3, seed=3 if near else 4, sway=sway, width=3.0)
    tuft(cv, hem[0] + uy * 6, hem[1] - ux * 6, a - 52, 46, 12, 3, seed=5 if near else 6, sway=sway, width=3.0)


def draw_arm(cv, shoulder, target, p, near, grip="round", outward=1, sway=0.0):
    """A plaid flannel sleeve, straw at the cuff, and a burlap mitten."""
    elbow, wrist = bend(shoulder, UPPER, FORE, target, outward=outward)
    colour = PLAID if near else mix(PLAID, PLAID_SHADE, 0.35)
    m = art.limb(cv, [shoulder, elbow, wrist], 17.5, colour, LINE, 3.0, 15, shade=PLAID_SHADE,
                 light=PLAID_LIGHT if near else None, caps=(False, False))
    cv.pattern(m, PLAID_DARK, 12.0, 3.0, angle=12, alpha=0.30)
    cv.pattern(m, PLAID_DARK, 12.0, 3.0, angle=102, alpha=0.30)
    cv.pattern(m, PLAID_THIN, 12.0, 0.9, angle=12, alpha=0.35, offset=6)
    ux, uy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    a = math.degrees(math.atan2(uy, ux))
    # Straw sticking out of the cuff, round the mitten.
    tuft(cv, wrist[0] + ux * 2, wrist[1] + uy * 2, a, 110, 12, 5, seed=1 if near else 2, sway=sway, width=2.8)
    hx, hy = wrist[0] + ux * 8.5, wrist[1] + uy * 8.5
    hm = art.hand(cv, hx, hy, 8.4, BURLAP, LINE, BURLAP_SHADE, kind=grip, angle=a, line_width=2.4)
    cv.pattern(hm, WEAVE, 4.0, 0.7, angle=a, alpha=0.18)
    return (hx, hy), a


def draw_body(cv, p):
    """The flannel shirt, the top of the jeans, and the rope that holds them up."""
    top = SHOULDER_Y + drop(p)
    waist = HIP_Y - 12 + p["crouch"] * 0.5
    # The jeans' seat, under the shirt.
    hips = spline([(-34, waist - 4), (36, waist - 4), (38, waist + 16), (24, waist + 24), (-22, waist + 24), (-36, waist + 14)], n=6)
    jm = cv.fill(hips, DENIM, line=LINE, width=3.0)
    cv.shade(jm, DENIM_SHADE, depth=8)
    # The shirt: round, a little wider at the belly.
    shirt = spline([(-30, top - 8), (-41, top + 14), (-44, waist - 14), (-38, waist + 2), (0, waist + 5), (38, waist + 3),
                    (44, waist - 12), (42, top + 14), (32, top - 8), (0, top - 12)], n=8)
    m = cv.fill(shirt, PLAID, line=LINE, width=3.2)
    cv.pattern(m, PLAID_DARK, 14.0, 3.6, angle=0, alpha=0.32)
    cv.pattern(m, PLAID_DARK, 14.0, 3.6, angle=90, alpha=0.32)
    cv.pattern(m, PLAID_THIN, 14.0, 1.0, angle=0, alpha=0.4, offset=7)
    cv.pattern(m, PLAID_THIN, 14.0, 1.0, angle=90, alpha=0.4, offset=7)
    cv.shade(m, PLAID_SHADE, depth=12, soft=2)
    cv.rim(m, PLAID_LIGHT, depth=2.0, alpha=0.6)
    # The button stand down the front, wooden buttons.
    cv.stroke(spline([(14, top - 2), (15, top + 24), (15, waist + 2)], closed=False, n=5), mix(PLAID_SHADE, LINE, 0.4), 2.0)
    for by in (top + 16, top + 32):
        b = cv.fill(oval(19, by, 3.2, 3.2, n=16), WOOD, line=LINE, width=1.5)
        cv.within(b, oval(18.2, by - 0.8, 1.1, 1.0, n=10), (255, 226, 180))
    # A pocket on his chest, and patches.
    pocket = [(24, top + 8), (37, top + 7), (37, top + 22), (31, top + 25), (24, top + 22)]
    pm = cv.fill(pocket, PLAID, line=LINE, width=1.8)
    cv.pattern(pm, PLAID_DARK, 7.0, 2.0, angle=45, alpha=0.3)
    cv.stroke([(24, top + 12), (37, top + 11)], LINE, 1.4, alpha=0.8)
    patch(cv, [(-36, top + 22), (-16, top + 19), (-14, top + 40), (-34, top + 42)], MUSTARD, MUSTARD_SHADE, within=m)
    patch(cv, [(26, waist - 22), (40, waist - 24), (42, waist - 10), (28, waist - 8)], DENIM, DENIM_SHADE, within=m, width=1.6)
    # The rope: twisted, round his middle, knotted at the front, the ends hanging free.
    belt = [(-42, waist - 2), (-10, waist + 3), (20, waist + 3), (44, waist - 1)]
    path = spline(belt, closed=False, n=8)
    cv.paint(cv.mask(art.ribbon(path, 8.4 + 5)), LINE)
    rm = cv.mask(art.ribbon(path, 8.4))
    cv.paint(rm, ROPE)
    cv.pattern(rm, ROPE_SHADE, 5.0, 1.6, angle=60, alpha=0.9)
    cv.rim(rm, ROPE_LIGHT, depth=1.2, alpha=0.6)
    kx, ky = -24.0, waist + 2
    sw = p["rope"]
    for side, length in ((-1, 15.0), (1, 19.0)):
        end = spline([(kx, ky), (kx + side * 4 + sw * 0.3, ky + length * 0.5), (kx + side * 7 + sw, ky + length)], closed=False, n=6)
        cv.paint(cv.mask(art.ribbon(end, 6.6 + 4.6, 5.6 + 4.6)), LINE)
        em = cv.mask(art.ribbon(end, 6.6, 5.6))
        cv.paint(em, ROPE)
        cv.pattern(em, ROPE_SHADE, 4.6, 1.4, angle=60, alpha=0.9)
        tx, ty = end[-1]
        for k in (-1, 0, 1):                     # frayed ends
            cv.stroke([(tx + k * 2, ty), (tx + k * 3 + sw * 0.1, ty + 6)], ROPE_SHADE, 1.4)
    knot = cv.fill(oval(kx, ky, 7.0, 6.0, n=20), ROPE, line=LINE, width=2.2)
    cv.pattern(knot, ROPE_SHADE, 4.0, 1.4, angle=-30, alpha=0.9)
    cv.rim(knot, ROPE_LIGHT, depth=1.2, alpha=0.7)
    return m


def draw_collar(cv, p):
    """The bottom of the sack, flaring out over his shoulders below the twine, with straw
    poking out from under it."""
    top = SHOULDER_Y + drop(p)
    tie_y = NECK[1] - 2 + drop(p)
    sw = p["straw"]
    for a, sp, n, seed in ((150, 50, 5, 21), (40, 40, 4, 22), (100, 60, 6, 23)):
        tuft(cv, 4 + 34 * math.cos(math.radians(a)), top + 2 + 6 * math.sin(math.radians(a)), a, sp, 15, n, seed=seed,
             sway=sw * 0.6, width=3.2)
    # The flare: a ruffle of burlap with a frayed hem.
    hem = []
    for i in range(13):
        u = i / 12
        x = lerp(-38, 46, u)
        y = top + 8 + 5 * math.sin(math.pi * u) + (2.5 if i % 2 else -1.5)
        hem.append((x, y))
    flare = [(-16, tie_y + 2), (24, tie_y + 2)] + list(reversed(hem))
    m = cv.fill(spline(flare, n=4), BURLAP, line=LINE, width=2.8)
    cv.pattern(m, WEAVE, 5.0, 0.9, angle=0, alpha=0.14)
    cv.pattern(m, WEAVE, 5.0, 0.9, angle=90, alpha=0.14)
    cv.shade(m, BURLAP_SHADE, depth=6, soft=1)
    for i in range(1, 6):                        # gathers
        x = lerp(-28, 38, i / 6)
        cv.brush([(lerp(-10, 18, i / 6), tie_y + 4), (x, top + 6)], BURLAP_DEEP, 2.0, 0.6, taper=0.3, alpha=0.6)
    return m


def draw_twine(cv, p):
    """The twine tied round his neck, in a bow at the front."""
    tie_y = NECK[1] - 2 + drop(p)
    band = spline([(-18, tie_y - 2), (2, tie_y + 2), (26, tie_y - 1)], closed=False, n=6)
    cv.paint(cv.mask(art.ribbon(band, 4.4 + 3.6)), LINE)
    cv.paint(cv.mask(art.ribbon(band, 4.4)), TWINE)
    bx, by = 18.0, tie_y + 1
    sw = p["twine"]
    for side in (-1, 1):
        loop = spline([(bx, by), (bx + side * 8, by - 6), (bx + side * 11, by - 1), (bx + side * 6, by + 2)], n=4)
        cv.fill(loop, TWINE, line=LINE, width=1.8)
        end = spline([(bx, by + 1), (bx + side * 4 + sw * 0.3, by + 8), (bx + side * 5 + sw * 0.6, by + 14)], closed=False, n=4)
        cv.paint(cv.mask(art.ribbon(end, 2.6 + 3.2, 1.8 + 3.2)), LINE)
        cv.paint(cv.mask(art.ribbon(end, 2.6, 1.8)), TWINE)
    cv.fill(oval(bx, by, 3.2, 2.8, n=14), TWINE, line=LINE, width=1.6)


# ---- the head
def button_eye(cv, x, y, r, kind, look, colour, holes, far=False, lid=0.0):
    """A button for an eye: open, wide, sparkle, half, closed, happy, squint or spiral."""
    if kind in ("closed", "happy", "squint"):
        art.eye(cv, x, y - r * 0.1, r * 0.95, r * 1.05, kind, (0, 0), lash=LINE, far=far)
        return
    if kind == "wide":
        r *= 1.12
    lx, ly = look
    x, y = x + lx * r * 0.16, y + ly * r * 0.14
    cv.paint(cv.mask(oval(x + 1.2, y + 2.4, r * 1.04, r * 1.0)).blurred(cv.units(1.2)), BURLAP_DEEP, 0.55)
    m = cv.fill(oval(x, y, r, r * 0.98, n=40), colour, line=LINE, width=2.4)
    rim = mix(colour, (255, 255, 255), 0.30)
    cv.paint(cv.line_mask(oval(x, y, r * 0.74, r * 0.72, n=36), r * 0.15, closed=True) & m, rim, 0.85)
    cv.shade(m, mix(colour, (0, 0, 0), 0.35), depth=r * 0.30)
    hole = mix(colour, (0, 0, 0), 0.55)
    if kind == "spiral":
        pts = [(x + r * 0.62 * (k / 40) * math.cos(k * 0.5), y + r * 0.60 * (k / 40) * math.sin(k * 0.5)) for k in range(41)]
        cv.stroke(pts, CREAM, r * 0.14)
    else:
        if holes == 4:
            hs = [(x + dx * r * 0.22, y + dy * r * 0.22) for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
            for hx, hy in hs:
                cv.paint(cv.mask(oval(hx, hy, r * 0.11, r * 0.11, n=12)), hole)
            cv.stroke([hs[0], hs[3]], CREAM, r * 0.10)
            cv.stroke([hs[1], hs[2]], CREAM, r * 0.10)
        else:
            hs = [(x - r * 0.22, y), (x + r * 0.22, y)]
            for hx, hy in hs:
                cv.paint(cv.mask(oval(hx, hy, r * 0.12, r * 0.12, n=12)), hole)
            cv.stroke(hs, CREAM, r * 0.11)
    # Glints, so the buttons look bright and alive.
    if kind == "sparkle":
        art.sparkle(cv, x - r * 0.38, y - r * 0.38, r * 0.55, (255, 255, 255), None, 0.95)
        art.sparkle(cv, x + r * 0.42, y + r * 0.40, r * 0.30, (255, 255, 255), None, 0.9)
    elif kind != "spiral":
        cv.within(m, oval(x - r * 0.40, y - r * 0.42, r * 0.30, r * 0.20, -35), (255, 255, 255), 0.95)
        cv.within(m, oval(x + r * 0.44, y + r * 0.40, r * 0.11, r * 0.09), (255, 255, 255), 0.85)
    if kind == "half" or lid > 0:
        # A burlap lid comes down over the top of the button.
        drop_ = 0.45 if kind == "half" else lid
        edge_y = y - r * 1.1 + 2.1 * r * drop_
        cover = [(x - r * 1.3, y - r * 1.5), (x + r * 1.3, y - r * 1.5), (x + r * 1.3, edge_y), (x, edge_y + r * 0.18),
                 (x - r * 1.3, edge_y)]
        cm = cv.mask(cover) & m.grown(cv.units(2.6))
        cv.paint(cm, BURLAP)
        cv.pattern(cm, WEAVE, 5.0, 0.9, angle=0, alpha=0.14)
        cv.brush(spline([(x - r * 1.0, edge_y), (x, edge_y + r * 0.18), (x + r * 1.0, edge_y)], closed=False, n=5),
                 LINE, 2.4, 2.0, taper=0.2)


def stitched_mouth(cv, x, y, kind, w):
    """A mouth sewn in dark thread: smile, grin, open, o, flat, wavy or frown."""
    if kind in ("smile", "flat", "wavy", "frown", "smirk"):
        if kind == "smile":
            pts = [(x - w * 0.5, y - w * 0.14), (x - w * 0.2, y + w * 0.10), (x + w * 0.2, y + w * 0.12), (x + w * 0.52, y - w * 0.12)]
        elif kind == "smirk":
            pts = [(x - w * 0.45, y + w * 0.02), (x, y + w * 0.10), (x + w * 0.5, y - w * 0.16)]
        elif kind == "flat":
            pts = [(x - w * 0.4, y), (x + w * 0.4, y + w * 0.02)]
        elif kind == "frown":
            pts = [(x - w * 0.42, y + w * 0.12), (x, y - w * 0.04), (x + w * 0.42, y + w * 0.12)]
        else:
            pts = [(x - w * 0.5 + w * i / 6, y + w * 0.07 * (1 if i % 2 else -1)) for i in range(7)]
        line = spline(pts, closed=False, n=6)
        cv.brush(line, THREAD, w * 0.085, w * 0.085, taper=0.2)
        stitches(cv, line, THREAD, spacing=w * 0.2, length=w * 0.2, width=w * 0.05, kind="tick")
        return
    depth = {"grin": 0.36, "open": 0.52, "o": 0.0}[kind]
    if kind == "o":
        pts = oval(x, y + w * 0.06, w * 0.18, w * 0.22, n=24)
    else:
        pts = spline([(x - w * 0.52, y - w * 0.10), (x, y - w * 0.04), (x + w * 0.52, y - w * 0.12),
                      (x + w * 0.30, y + w * depth * 0.8), (x, y + w * depth), (x - w * 0.30, y + w * depth * 0.8)], n=6)
    m = cv.fill(pts, (96, 46, 44), line=THREAD, width=w * 0.08)
    cv.within(m, oval(x + w * 0.04, y + w * (depth if depth else 0.22) * 0.95, w * 0.26, w * 0.14), (196, 96, 98))
    stitches(cv, pts + [pts[0]], THREAD, spacing=w * 0.2, length=w * 0.16, width=w * 0.05, kind="tick")


def draw_head(cv, p):
    """The sack: seam, face, cheeks and nose, the hat, and his crow on it."""
    hx, hy = HEAD
    hy += drop(p)
    cv.push(rotate=p["tilt"], about=(NECK[0], NECK[1] + drop(p)), move=(0, p["nod"]))
    head = spline([(hx - 4, hy - 62), (hx + 40, hy - 56), (hx + 62, hy - 30), (hx + 67, hy + 4), (hx + 58, hy + 34),
                   (hx + 40, hy + 50), (hx + 18, hy + 61), (hx - 14, hy + 61), (hx - 36, hy + 50), (hx - 57, hy + 30),
                   (hx - 67, hy - 2), (hx - 61, hy - 34), (hx - 38, hy - 56)], n=8)
    m = cv.fill(head, BURLAP, line=LINE, width=3.2)
    cv.pattern(m, WEAVE, 5.2, 1.0, angle=-4, alpha=0.15)
    cv.pattern(m, WEAVE, 5.2, 1.0, angle=86, alpha=0.15)
    for i in range(4):                           # slubs: thicker threads in the weave
        sx = hx - 40 + 26 * i + 8 * rnd(i, 1)
        sy = hy - 20 + 40 * rnd(i, 2)
        cv.brush([(sx, sy), (sx + 14, sy - 1)], WEAVE, 1.6, 0.6, taper=0.4, alpha=0.35)
    cv.shade(m, BURLAP_SHADE, depth=10, soft=3)
    cv.rim(m, BURLAP_LIGHT, depth=2.4, alpha=0.7)
    cv.soft(m, oval(hx + 6, hy - 46, 78, 18), BURLAP_SHADE, blur=8, alpha=0.75)   # the hat's shadow
    # The seam up the back of the sack.
    seam = spline([(hx - 50, hy - 46), (hx - 56, hy - 10), (hx - 46, hy + 26), (hx - 30, hy + 52)], closed=False, n=6)
    cv.brush(seam, BURLAP_DEEP, 2.0, 2.0, taper=0.1, alpha=0.8)
    stitches(cv, seam, THREAD, spacing=7.0, length=5.0, width=1.5, kind="tick")
    # The face, turned a little to the right.
    eye_y = hy + 4
    kinds = p["eyes"] if isinstance(p["eyes"], tuple) else (p["eyes"], p["eyes"])
    look = p["look"]
    button_eye(cv, hx - 10, eye_y, 13.0, kinds[0], look, NAVY, 4, far=False)
    button_eye(cv, hx + 40, eye_y - 1, 10.0, kinds[1], look, BROWN_EYE, 2, far=True)
    # Rose patches for cheeks.
    for cx, cy, r in ((hx - 30, eye_y + 26, 9.0), (hx + 55, eye_y + 23, 6.0)):
        cm = cv.fill(oval(cx, cy, r, r * 0.9, n=24), CHEEK, line=LINE, width=1.6)
        cv.shade(cm, CHEEK_SHADE, depth=r * 0.3)
        stitches(cv, oval(cx, cy, r * 0.68, r * 0.62, n=24) + [oval(cx, cy, r * 0.68, r * 0.62, n=24)[0]], CREAM,
                 spacing=4.0, length=2.0, width=1.0)
    # A little patch of a nose.
    nose = spline([(hx + 13, eye_y + 16), (hx + 28, eye_y + 15), (hx + 21, eye_y + 27)], n=3)
    nm = cv.fill(nose, NOSE, line=LINE, width=1.8)
    cv.shade(nm, NOSE_SHADE, depth=2.5)
    cv.stroke([(hx + 17, eye_y + 18), (hx + 19, eye_y + 21)], CREAM, 1.1)
    cv.stroke([(hx + 24, eye_y + 18), (hx + 22, eye_y + 21)], CREAM, 1.1)
    stitched_mouth(cv, hx + 20, eye_y + 38, p["mouth"], 30)
    draw_hat(cv, p, hx, hy)
    cv.pop()


# ---- the hat
def brim_shape(cx, cy, rx, ry, droop, lobes=7, seed=0):
    """The floppy brim, seen a little from above: an ellipse whose ends droop (or flip up) and
    whose edge waves."""
    pts = []
    n = 56
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        side = x / rx
        y += droop * side * side * (1 if side > 0 else 0.55) - 4 * side
        wob = 1 + 0.035 * math.sin(lobes * a + seed)
        pts.append((cx + x * wob, cy + y * wob))
    return pts


def draw_hat(cv, p, hx, hy):
    """The straw hat: a floppy brim, a dented crown with a patch, a green band and a sunflower."""
    off, lift, tip = p["hat_off"], p["hat_lift"], p["hat_tip"]
    base = hy - 44
    cv.push(rotate=14 * off + 14 * tip - 0.3 * lift, about=(hx + 10, base), move=(4 * off + 4 * tip, 18 * off - lift + 4 * tip))
    droop = 10 + p["brim"]
    # The brim.
    rim_pts = brim_shape(hx + 8, base + 4, 110, 25, droop)
    bm = cv.fill(rim_pts, HAT, line=LINE, width=3.2)
    for k, s in enumerate((0.9, 0.78, 0.66)):    # woven rows round the brim
        ring = brim_shape(hx + 8, base + 4, 110 * s, 25 * s, droop * s * s)
        cv.paint(cv.line_mask(ring, 1.6, closed=True) & bm, HAT_ROW, 0.55)
    cv.pattern(bm, HAT_ROW, 6.0, 0.8, angle=70, alpha=0.18)
    cv.shade(bm, HAT_SHADE, depth=8, soft=1.5)
    cv.rim(bm, HAT_LIGHT, depth=2.0, alpha=0.8)
    # Frayed straw round the edge.
    for i in range(0, len(rim_pts), 4):
        x, y = rim_pts[i]
        dx, dy = x - (hx + 8), (y - (base + 4)) * 3.2
        a = math.degrees(math.atan2(dy, dx)) + 18 * (rnd(i, 4) - 0.5)
        if rnd(i, 5) > 0.35:
            straw(cv, x - math.cos(math.radians(a)) * 3, y - math.sin(math.radians(a)) * 2, a, 5 + 6 * rnd(i, 6), 2.2,
                  tone=i, line_width=1.1)
    # The crown: dented on top and leaning back a little.
    crown = spline([(hx - 44, base + 6), (hx - 50, base - 18), (hx - 44, base - 44), (hx - 24, base - 60), (hx - 2, base - 56),
                    (hx + 12, base - 64), (hx + 34, base - 52), (hx + 48, base - 26), (hx + 50, base + 6), (hx + 4, base + 12)], n=8)
    cm = cv.fill(crown, HAT, line=LINE, width=3.2)
    for k in range(1, 6):                        # rows of plaited straw
        yy = base + 6 - k * 11
        row = [(hx - 54, yy + 3), (hx, yy - 3), (hx + 54, yy + 3)]
        cv.paint(cv.line_mask(spline(row, closed=False, n=6), 1.6) & cm, HAT_ROW, 0.6)
    cv.pattern(cm, HAT_ROW, 6.0, 0.8, angle=80, alpha=0.2)
    cv.shade(cm, HAT_SHADE, depth=12, soft=2)
    cv.rim(cm, HAT_LIGHT, depth=2.2, alpha=0.8)
    cv.brush(spline([(hx - 4, base - 54), (hx + 2, base - 40), (hx + 6, base - 30)], closed=False, n=4), HAT_SHADE, 3.0, 0.8,
             taper=0.3, alpha=0.8)                 # the dent
    patch(cv, [(hx - 34, base - 40), (hx - 16, base - 44), (hx - 13, base - 25), (hx - 31, base - 22)], DENIM, DENIM_SHADE,
          within=cm, width=1.6)
    # The band, round the bottom of the crown.
    band = spline([(hx - 47, base - 12), (hx, base - 6), (hx + 50, base - 12), (hx + 51, base + 2), (hx, base + 9),
                   (hx - 46, base + 1)], n=6)
    nm = cv.fill(band, BAND, line=LINE, width=2.4)
    cv.shade(nm, BAND_SHADE, depth=4)
    cv.within(nm, spline([(hx - 46, base - 7), (hx, base - 1), (hx + 50, base - 7), (hx + 50, base - 4), (hx, base + 2),
                          (hx - 46, base - 4)], n=4), BAND_LIGHT, alpha=0.5)
    draw_sunflower(cv, hx + 36, base - 6, 12.0)
    if p["crow"] is not None:
        draw_crow_on_hat(cv, p, hx, base)
    cv.pop()


def draw_sunflower(cv, x, y, r, turn_=0.0):
    """A sunflower: a leaf, a ring of petals and a seedy middle."""
    leaf = spline([(x - 4, y + 2), (x - 20, y - 6), (x - 26, y - 16), (x - 12, y - 12)], n=4)
    lm = cv.fill(leaf, LEAF, line=LINE, width=1.8)
    cv.shade(lm, LEAF_SHADE, depth=3)
    for k in range(12):
        a = math.radians(k * 30 + turn_)
        px, py = x + math.cos(a) * r * 0.72, y + math.sin(a) * r * 0.72
        pm = cv.fill(oval(px, py, r * 0.42, r * 0.17, math.degrees(a)), PETAL, line=LINE, width=1.4)
        cv.shade(pm, PETAL_SHADE, depth=1.6)
    cm = cv.fill(oval(x, y, r * 0.44, r * 0.42, n=24), SEEDS, line=LINE, width=1.6)
    for k in range(6):
        cv.within(cm, oval(x + r * 0.2 * math.cos(k), y + r * 0.2 * math.sin(k * 1.7), 0.9, 0.9, n=8), (176, 116, 64))
    cv.within(cm, oval(x - r * 0.12, y - r * 0.14, r * 0.14, r * 0.1), (186, 128, 76), alpha=0.8)


# ---- the crow
CROW_PERCH = ((-2.0, -62.0), (86.0, 10.0))         # on top of the crown, and out on the front of the brim (from the band)


def crow(cv, x, y, s=1.0, kind="sit", face=1, flap=0.0, look=0.0, hop=0.0):
    """His crow, standing on (x, y): sit, caw, peck, sleep, hop or fly (`flap` -1 to 1)."""
    cv.push(move=(x, y - hop), scale=(face * s, s))
    flying = kind == "fly"
    squash = 0.10 if kind == "hop" and hop < 2 else 0.0
    cv.push(scale=(1 + squash, 1 - squash))
    if not flying:                                 # feet
        for fx in (-3.5, 3.5):
            cv.stroke([(fx, -7), (fx, 0)], LINE, 3.6)
            cv.stroke([(fx, -7), (fx, 0)], BEAK_SHADE, 1.6)
            for dx in (-3.0, 0.0, 3.0):
                cv.stroke([(fx, 0), (fx + dx, 1.5)], BEAK_SHADE, 1.4)
    body_y = -16 if not flying else -10
    tail = [(-12, body_y + 1), (-25, body_y - 3), (-27, body_y + 3), (-24, body_y + 8), (-10, body_y + 8)]
    cv.fill(spline(tail, n=3), CROW_SHADE, line=LINE, width=1.8)
    cv.stroke([(-22, body_y + 2), (-13, body_y + 4)], CROW_SHEEN, 1.0, alpha=0.6)
    puffed = 1.08 if kind == "sleep" else 1.0
    bm = cv.fill(oval(0, body_y, 14 * puffed, 12 * puffed, n=36), CROW, line=LINE, width=2.2)
    cv.within(bm, oval(5, body_y + 4, 8, 6.5), CROW_BELLY, alpha=0.9)
    cv.shade(bm, CROW_SHADE, depth=4)
    cv.rim(bm, CROW_SHEEN, depth=1.4, alpha=0.6)
    # The wing: folded at its side, or flapping.
    if flying or abs(flap) > 0.05:
        for side, k in ((-1, 0.8), (1, 1.0)):
            lift = flap
            tip = (-2 - 4 * side, body_y - 20 * lift * k - 2)
            wing = spline([(-6, body_y - 2), (tip[0] - 10, tip[1] - 2), (tip[0] - 2, tip[1] + 4), (tip[0] + 6, tip[1] + 6),
                           (6, body_y + 2)], n=4)
            cv.fill(wing, CROW_SHADE if side < 0 else CROW, line=LINE, width=1.8)
            cv.stroke([(tip[0] - 6, tip[1] + 2), (0, body_y)], CROW_SHEEN, 1.0, alpha=0.5)
    else:
        wing = spline([(-10, body_y - 4), (4, body_y - 5), (8, body_y + 2), (-2, body_y + 8), (-14, body_y + 5)], n=4)
        cv.fill(wing, CROW_SHADE, line=LINE, width=1.8)
        cv.stroke([(-8, body_y + 2), (4, body_y)], CROW_SHEEN, 1.0, alpha=0.5)
    # The head: tilted up to caw, down to peck, or tucked in to sleep.
    tilt = {"caw": -22.0, "peck": 34.0, "sleep": 12.0}.get(kind, 0.0) + 10 * look
    hx, hy = (9, body_y - 13) if kind != "sleep" else (7, body_y - 9)
    cv.push(rotate=tilt, about=(hx - 2, hy + 6))
    hm = cv.fill(oval(hx, hy, 10, 9.5, n=32), CROW, line=LINE, width=2.2)
    cv.shade(hm, CROW_SHADE, depth=3)
    cv.rim(hm, CROW_SHEEN, depth=1.2, alpha=0.6)
    for k in (-1, 1):                              # a tuft on its head
        cv.brush([(hx - 2 + k * 2, hy - 8), (hx - 4 + k * 4, hy - 15)], LINE, 2.6, 0.8, taper=0.2)
    opened = kind == "caw"
    upper = [(hx + 7, hy - 3), (hx + 19, hy + 1 - (2 if opened else 0)), (hx + 7, hy + 3)]
    lower = [(hx + 7, hy + 2), (hx + 16, hy + (7 if opened else 3)), (hx + 7, hy + 5)]
    cv.fill(lower, BEAK_SHADE, line=LINE, width=1.4)
    um = cv.fill(upper, BEAK, line=LINE, width=1.4)
    cv.within(um, oval(hx + 11, hy - 1, 3, 1.2), (255, 236, 176), alpha=0.8)
    if kind == "sleep":
        cv.brush(spline([(hx + 1, hy - 1), (hx + 4, hy + 1), (hx + 7, hy - 1)], closed=False, n=4), (236, 236, 255), 1.6, 1.6, taper=0.2)
    else:
        em = cv.fill(oval(hx + 4, hy - 2, 4.4, 4.8, n=20), (255, 255, 255), line=LINE, width=1.2)
        cv.within(em, oval(hx + 5 + 0.8 * look, hy - 1.6, 2.4, 3.0, n=16), (24, 22, 34))
        cv.within(em, oval(hx + 4.2, hy - 3.2, 1.0, 1.0, n=8), (255, 255, 255))
    cv.pop()
    cv.pop()
    cv.pop()


def draw_crow_on_hat(cv, p, hx, base):
    """The crow on the hat: `crow` 0 is on top of the crown, 1 out on the front of the brim."""
    u = float(p["crow"]) if not isinstance(p["crow"], str) else {"crown": 0.0, "brim": 1.0}[p["crow"]]
    (x0, y0), (x1, y1) = CROW_PERCH
    x, y = lerp(x0, x1, u), lerp(y0, y1, u) - 14 * math.sin(math.pi * u)
    crow(cv, hx + x, base + y + p["brim"] * 0.4 * u, 1.0, p["crow_kind"], p["crow_face"], p["crow_flap"], p["crow_look"], p["crow_hop"])


# ---------------------------------------------------------------- the whole of him
def render(pose, density=DENSITY):
    """One frame: Scarecrow in `pose`, as an RGBA array of the whole scene."""
    p = {**BASE, **pose}
    cv = art.Canvas(*VIEW, density)
    for item in p["back"]:
        item(cv)
    q = p["squash"]
    flip = -1.0 if p["flip"] else 1.0
    cv.push(move=(p["x"], p["y"]), rotate=p["lean"], scale=(flip * (1 + q * 0.6), 1 - q))
    sw = p["straw"]
    bs = back_shoulder(p)
    back_target = p["back_hand"] or hand_rest("back", p)
    if not p["back_front"]:
        draw_arm(cv, bs, back_target, p, False, p["back_grip"], outward=p["back_elbow"], sway=sw)
    hip_y = HIP_Y + p["crouch"]
    (fx, fy), (bx, by) = p["feet"]
    draw_leg(cv, (12, hip_y), (bx, by), p, near=False, sway=sw)
    draw_leg(cv, (-10, hip_y), (fx, fy), p, near=True, sway=sw)
    draw_body(cv, p)
    draw_collar(cv, p)
    draw_twine(cv, p)
    draw_head(cv, p)
    if p["held"] is not None:
        p["held"](cv)
    if p["back_front"]:
        draw_arm(cv, bs, back_target, p, True, p["back_grip"], outward=p["back_elbow"], sway=sw)
    fs = front_shoulder(p)
    draw_arm(cv, fs, p["front_hand"] or hand_rest("front", p), p, True, p["front_grip"], outward=p["front_elbow"], sway=sw)
    cv.pop()
    for item in p["front"]:
        item(cv)
    return cv.picture()


# ---------------------------------------------------------------- things in the scene
def hay_bale(cv, x0=-92.0, x1=30.0, top=-30.0):
    """The hay bale he sits on: a block of golden hay tied with twine, wisps poking out."""
    for i in range(9):                            # wisps along the top, behind
        x = lerp(x0 + 8, x1 - 8, i / 8)
        straw(cv, x, top + 4, -90 + 50 * (rnd(i, 30) - 0.5), 8 + 6 * rnd(i, 31), 2.6, tone=i, line_width=1.1)
    shape = spline([(x0, top + 6), (x0 + 6, top), (x1 - 6, top - 1), (x1, top + 5), (x1 + 1, -4), (x1 - 5, 0), (x0 + 5, 0),
                    (x0 - 1, -5)], n=5)
    m = cv.fill(shape, BALE, line=LINE, width=3.0)
    cv.pattern(m, BALE_SHADE, 5.0, 1.0, angle=84, alpha=0.45)
    cv.pattern(m, BALE_LIGHT, 9.0, 1.0, angle=98, alpha=0.5, offset=3)
    cv.shade(m, BALE_SHADE, depth=8, soft=1)
    cv.rim(m, BALE_LIGHT, depth=2.0, alpha=0.8)
    cv.within(m, [(x0, top - 2), (x1, top - 2), (x1, top + 7), (x0, top + 7)], BALE_LIGHT, alpha=0.45)   # its top, in the light
    for bx in (x0 + 26, x1 - 24):                 # two bands of twine
        band = [(bx - 2.5, top), (bx + 2.5, top), (bx + 3.5, 0), (bx - 1.5, 0)]
        cv.paint(cv.mask(band).grown(cv.units(1.2)) & m, LINE)
        cv.paint(cv.mask(band) & m, BALE_TWINE)
    for i in range(5):                            # wisps at the sides
        straw(cv, x1 - 1, top + 8 + 6 * i, -10 + 30 * (rnd(i, 32) - 0.5), 6 + 5 * rnd(i, 33), 2.4, tone=i + 1, line_width=1.0)
        straw(cv, x0 + 1, top + 10 + 6 * i, 190 + 30 * (rnd(i, 34) - 0.5), 6 + 5 * rnd(i, 35), 2.4, tone=i + 2, line_width=1.0)


def pumpkin(cv, x, y, r, lit=0.0, size=1.0, tilt=0.0):
    """A pumpkin resting on (x, y): ribbed, a curly stem; `lit` lights the friendly face carved
    in it from inside."""
    if size <= 0.01:
        return
    r *= size
    cv.push(rotate=tilt, about=(x, y))
    if lit > 0:
        cv.paint(cv.mask(oval(x, y - r * 0.85, r * 2.0, r * 1.7, n=40)).blurred(cv.units(r * 0.6)), GLOW, 0.35 * lit)
    cy = y - r * 0.82
    for dx, w, tone in ((-0.52, 0.56, 0.35), (0.52, 0.56, 0.35), (-0.26, 0.6, 0.15), (0.26, 0.6, 0.15), (0.0, 0.62, 0.0)):
        lm = cv.fill(oval(x + dx * r, cy, w * r, r * 0.82, n=36), mix(PUMPKIN, PUMPKIN_SHADE, tone), line=LINE, width=2.2)
        cv.shade(lm, PUMPKIN_SHADE, depth=r * 0.18)
        if dx >= 0:
            cv.rim(lm, PUMPKIN_LIGHT, depth=r * 0.06, alpha=0.6)
    # The stem, with a curl of vine and a leaf.
    stem = [(x - r * 0.08, cy - r * 0.7), (x + r * 0.10, cy - r * 0.72), (x + r * 0.16, cy - r * 1.05), (x + r * 0.02, cy - r * 1.08)]
    sm = cv.fill(stem, PUMPKIN_STEM, line=LINE, width=1.8)
    cv.shade(sm, mix(PUMPKIN_STEM, LINE, 0.3), depth=2)
    curl = [(x + r * 0.12, cy - r * 0.9), (x + r * 0.42, cy - r * 1.05), (x + r * 0.5, cy - r * 0.85), (x + r * 0.36, cy - r * 0.8)]
    cv.stroke(spline(curl, closed=False, n=5), LINE, 2.6)
    cv.stroke(spline(curl, closed=False, n=5), LEAF, 1.2)
    # A friendly face, carved in: dark until it is lit.
    inside = mix((90, 40, 24), GLOW, lit)
    for side in (-1, 1):
        ex = x + side * r * 0.3
        cv.fill([(ex - r * 0.13, cy - r * 0.05), (ex + r * 0.13, cy - r * 0.05), (ex, cy - r * 0.3)], inside, line=LINE, width=1.4)
    cv.fill([(x - r * 0.07, cy + r * 0.08), (x + r * 0.07, cy + r * 0.08), (x, cy - r * 0.04)], inside, line=LINE, width=1.2)
    grin = [(x - r * 0.45, cy + r * 0.18), (x - r * 0.2, cy + r * 0.28), (x - r * 0.1, cy + r * 0.22), (x, cy + r * 0.3),
            (x + r * 0.1, cy + r * 0.22), (x + r * 0.2, cy + r * 0.28), (x + r * 0.45, cy + r * 0.18), (x + r * 0.24, cy + r * 0.46),
            (x, cy + r * 0.5), (x - r * 0.24, cy + r * 0.46)]
    gm = cv.fill(grin, inside, line=LINE, width=1.4)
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
    cv.paint(m.grown(cv.units(1.2)), LINE, alpha)
    cv.paint(m, colour, alpha)
    cv.shade(m, mix(colour, (60, 20, 20), 0.35), depth=size * 0.3, alpha=alpha)
    for k in (-1, 0, 1):
        a = math.radians(angle - 90 + k * 55)
        cv.stroke([(x, y), (x + size * 0.7 * math.cos(a), y + size * 0.7 * math.sin(a))], mix(colour, LINE, 0.45), 0.9, alpha=alpha * 0.8)
    a = math.radians(angle + 90)
    cv.stroke([(x, y), (x + size * 0.9 * math.cos(a), y + size * 0.9 * math.sin(a))], LINE, 1.4, alpha=alpha)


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
    cv.paint(m.grown(cv.units(1.8)), LINE, alpha)
    cv.paint(m, HEART, alpha)
    cv.within(m, oval(x - size * 0.35, y - size * 0.35, size * 0.22, size * 0.14, -30), (255, 220, 226), alpha * 0.9)


def dust(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, DUST, (150, 126, 96), alpha, seed=seed, shade=(206, 184, 146))


def magic_puff(cv, x, y, r, alpha, seed=0):
    art.puff(cv, x, y, r, (255, 240, 200), (200, 140, 80), alpha, seed=seed, shade=(250, 214, 150))
    for k in range(5):
        a = 2 * math.pi * (k / 5 + rnd(seed, k) * 0.1)
        art.sparkle(cv, x + r * 1.2 * math.cos(a), y + r * 1.0 * math.sin(a), 6 + 3 * rnd(seed, k + 5), (255, 250, 220), LINE, alpha)


# ---------------------------------------------------------------- what Scarecrow does
REST_F = (-40.0, -65.0)                  # where his hands hang
REST_B = (40.0, -68.0)
SEAT = dict(seated=True, crouch=16.0, feet=((24.0, 0.0), (38.0, -2.0)))
CROWN_TOP = (6.0, -290.0)                # where his crow stands on the hat, in the scene


def blink(t, times, length=0.14):
    return "closed" if any(b <= t < b + length for b in times) else None


def walk_feet(t, period=0.5, stride=38.0, lift=12.0):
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


def between(a, b, u):
    """The point `u` of the way from a to b."""
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u)


def arc_path(a, b, u, height):
    """A point `u` of the way from a to b, along an arc `height` units high."""
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u) - height * math.sin(math.pi * u)


def breeze(t, period=4.0):
    """Swaying gently in the wind (the springs add the follow-through)."""
    return dict(lean=1.5 * wave(t, period), tilt=2.5 * wave(t, period, -0.12), straw=5 * wave(t, period / 2),
                brim=2 * wave(t, period / 1.5), rope=3 * wave(t, period), twine=2 * wave(t, period / 2),
                front_hand=(REST_F[0] - 2 * wave(t, period), REST_F[1] + wave(t, period, 0.25)),
                back_hand=(REST_B[0] + 2 * wave(t, period), REST_B[1] - wave(t, period, 0.25)))


def idle(t):
    """Standing about, swaying in the breeze. His crow hops down the hat to the brim, peers at
    him and caws, and hops back; a straw slips out of his sleeve, and he catches it and tucks
    it back into his collar. (The app adds the breathing.)"""
    p = dict(breeze(t), eyes=blink(t, (0.7, 7.4)) or "open", mouth="smile")
    front = []
    # The crow: two hops down to the front of the brim, a look and a caw, and two hops back.
    hops = ((1.2, 0.0, 0.5), (1.6, 0.5, 1.0), (3.7, 1.0, 0.5), (4.1, 0.5, 0.0))
    u, hop = 0.0, 0.0
    for start, a, b in hops:
        if t >= start:
            k = smooth(t, start, start + 0.28)
            u = lerp(a, b, k)
            hop = 10 * math.sin(math.pi * k) if k < 1 else 0.0
    p.update(crow=u, crow_hop=hop, crow_kind="hop" if hop > 0.5 else "sit", crow_face=-1 if 3.45 < t < 4.6 else 1)
    if 2.0 < t < 2.6:
        p.update(crow_kind="peck", crow_look=-1.0)
    elif 2.6 <= t < 3.1:
        p.update(crow_kind="caw")
    look_up = bump(t, 1.9, 0.3, 1.3, 0.3)
    if look_up > 0:
        p.update(look=(0.5 * look_up, -1.0 * look_up), tilt=p["tilt"] - 5 * look_up)
        if 2.7 < t < 3.3:
            p.update(eyes="happy", mouth="grin")
    # The straw that slips out of his sleeve.
    if 4.8 <= t < 6.25:
        if t < 5.3:
            u_ = ramp(t, 4.8, 5.3)
            sx, sy = -50 + 10 * u_ + 4 * math.sin(u_ * 9), -58 + 24 * u_ * u_
            front.append(lambda cv, sx=sx, sy=sy, a=40 + 80 * u_: chaff(cv, sx, sy, a))
        p["look"] = (-0.6, 0.8)
        p["mouth"] = "o" if t < 5.6 else "smile"
    reach = bump(t, 5.05, 0.25, 0.0, 0.0) if t < 5.3 else 1.0
    if 5.05 <= t < 7.0:
        tuck = smooth(t, 5.4, 5.95)
        back = smooth(t, 6.3, 7.0)
        hx = lerp(lerp(REST_F[0], -38, reach), lerp(-6, REST_F[0], back), tuck)
        hy = lerp(lerp(REST_F[1], -40, reach), lerp(-110 + 4 * bump(t, 6.0, 0.08, 0.04, 0.1), REST_F[1], back), tuck)
        p.update(front_hand=(hx, hy), front_grip="fist" if t < 6.2 else "round", front_elbow=-1 if tuck > 0.3 else 1)
        if t < 6.15:
            front.append(lambda cv, hx=hx, hy=hy, a=-60 + 90 * tuck: chaff(cv, hx + 6, hy - 8, a, 12))
        if 6.15 <= t < 6.9:
            p.update(eyes="happy", mouth="grin", look=(0.0, 0.0))
    p["front"] = tuple(front)
    return p


def walk(t, period=0.5):
    """A loose, floppy walk: big swinging arms, bouncy knees, the hat flapping."""
    w = 2 * math.pi * t / period
    return dict(feet=walk_feet(t, period), crouch=3.0, y=-4 * math.sin(w) ** 2, lean=4 + 2 * math.sin(2 * w),
                tilt=-3 * math.sin(w), nod=1.5 * math.sin(2 * w),
                front_hand=(REST_F[0] - 14 * math.cos(w), REST_F[1] - 6 * abs(math.cos(w)) + 4),
                back_hand=(REST_B[0] + 12 * math.cos(w), REST_B[1] - 5 * abs(math.cos(w)) + 4),
                front_elbow=1 if math.cos(w) > 0 else -1, back_elbow=-1 if math.cos(w) > 0 else 1,
                straw=6 * math.sin(2 * w), rope=-5 + 3 * math.sin(2 * w), twine=3 * math.sin(2 * w),
                eyes="open", mouth="smile", crow=0.0, crow_kind="sit", crow_hop=1.5 * abs(math.sin(w)))


def swinging_feet(t, period=1.2):
    """Sitting, his feet out in front, kicking up one and then the other."""
    w = 2 * math.pi * t / period
    return ((24.0 + 3 * math.sin(w), -7 * max(0.0, math.sin(w))), (38.0 - 3 * math.sin(w), -2 - 7 * max(0.0, -math.sin(w))))


HAND_PERCH = (-60.0, -88.0)              # his hand held out for the crow (sitting)


def sitting(t):
    """Sat on his hay bale, swinging his feet. His crow flies down onto his hand; they look at
    each other, it chirps, he laughs, a heart; and it flies back up to his hat."""
    p = dict(SEAT, feet=swinging_feet(t), eyes=blink(t, (0.6, 5.6)) or "open", mouth="smile",
             straw=3 * wave(t, 3.0), rope=2 * wave(t, 3.0), back=(lambda cv: hay_bale(cv),))
    front = []
    out = smooth(t, 1.0, 1.35) * (1 - smooth(t, 4.4, 4.9))
    if out > 0:
        p.update(front_hand=between(REST_F, HAND_PERCH, out), front_grip="open" if out > 0.5 else "round",
                 front_elbow=-1)
    hand = p.get("front_hand", REST_F)
    perch = (hand[0] - 4, hand[1] - 6)
    if 1.2 <= t < 1.9:                          # down to his hand
        u = smooth(t, 1.2, 1.9)
        x, y = arc_path(CROWN_TOP, perch, u, 40)
        front.append(lambda cv, x=x, y=y: crow(cv, x, y, 1.0, "fly", -1, math.sin(2 * math.pi * t / 0.2)))
        p["crow"] = None
    elif 1.9 <= t < 4.3:                        # on his hand
        hop = 6 * bump(t, 3.5, 0.1, 0.0, 0.12) + 6 * bump(t, 3.75, 0.1, 0.0, 0.12)
        kind = "caw" if 2.4 < t < 2.8 else ("hop" if hop > 0.5 else "sit")
        front.append(lambda cv, kind=kind, hop=hop: crow(cv, perch[0], perch[1], 1.0, kind, 1, 0.0, 0.4, hop))
        p["crow"] = None
        p.update(look=(-0.8, -0.1), tilt=-6)
        if 2.6 < t < 3.3:
            p.update(eyes="happy", mouth="grin")
    elif 4.3 <= t < 5.0:                        # back up to his hat
        u = smooth(t, 4.3, 5.0)
        x, y = arc_path(perch, CROWN_TOP, u, 50)
        front.append(lambda cv, x=x, y=y: crow(cv, x, y, 1.0, "fly", 1, math.sin(2 * math.pi * t / 0.2)))
        p["crow"] = None
        p["look"] = (0.0, -0.9 * (1 - smooth(t, 4.7, 5.0)))
    else:
        p.update(crow=0.0, crow_kind="sit", crow_hop=6 * bump(t, 5.0, 0.0, 0.0, 0.15))
    love = bump(t, 3.2, 0.15, 0.6, 0.25)
    if love > 0:
        front.append(lambda cv, a=love: heart(cv, -66, -142 - 34 * ramp(t, 3.2, 4.2), 9 * (0.6 + 0.4 * a), a))
    p["front"] = tuple(front)
    return p


def asleep(t):
    """Asleep on his hay bale, his hat tipped over his eyes and his crow asleep on top of it.
    The app adds the breathing and the Zs."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0)
    return dict(SEAT, feet=((24.0, 0.0), (38.0, -1.0)), hat_off=1.0, eyes="closed", mouth="o" if breath > 0.6 else "smile",
                nod=2 + 3 * breath, tilt=8.0, lean=-3.0, straw=3 * breath, crow=0.15, crow_kind="sleep",
                front_hand=(-40.0, -52.0), back_hand=(38.0, -56.0), back=(lambda cv: hay_bale(cv),))


def dance(t):
    """The clip shown during every built-in dance move: a floppy hop on every beat, one arm
    flung up and then the other, knees knocking, his crow hopping along on his hat."""
    w = 2 * math.pi * t
    hop = math.sin(w) ** 2
    up_f = max(0.0, math.sin(w))
    up_b = max(0.0, -math.sin(w))
    return dict(y=-12 * hop, squash=0.05 * (1 - hop) ** 6 - 0.03 * hop, lean=5 * math.sin(w), tilt=-6 * math.sin(w),
                eyes="happy", mouth="grin",
                front_hand=(-52 + 4 * up_f, lerp(-70, -146, up_f)), front_elbow=-1 if up_f > 0.2 else 1,
                back_hand=(58 - 4 * up_b, lerp(-72, -144, up_b)), back_elbow=-1 if up_b > 0.2 else 1, back_front=up_b > 0.2,
                feet=((-12 + 4 * math.cos(2 * w), -6 * up_f), (12 - 4 * math.cos(2 * w), -6 * up_b)),
                straw=8 * math.sin(2 * w), rope=5 * math.sin(w), twine=4 * math.sin(2 * w),
                crow=0.0, crow_kind="hop", crow_hop=7 * abs(math.sin(w + 0.6)), crow_flap=0.5 * math.sin(4 * w))


# ---- Hoedown: a knee-slapping barn dance
HIPS_F, HIPS_B = (-22.0, -70.0), (30.0, -72.0)       # hands on his hips, elbows out


def hoedown(t):
    """Hoedown, eight beats: hands on hips, heel kicks; a slap on each knee; a clap over his
    head and a heel click in the air; a quick turn about; and he tips his hat, yee-haw!"""
    beat = t / 0.5
    k, f = int(beat), beat - int(beat)
    hop = math.sin(math.pi * f) if f < 1 else 0.0
    p = dict(eyes="happy", mouth="grin", front_hand=HIPS_F, back_hand=HIPS_B, front_grip="fist", back_grip="fist",
             front_elbow=1, back_elbow=-1, y=-8 * hop, straw=6 * math.sin(2 * math.pi * beat), rope=4 * math.sin(math.pi * beat),
             crow=0.0, crow_kind="hop", crow_hop=5 * math.sin(math.pi * ((beat + 0.3) % 1.0)))
    front, back = [], []
    if k in (0, 1):                               # heel kicks
        kick = math.sin(math.pi * f)
        if k == 0:
            p["feet"] = ((-14 + 24 * kick, -10 * kick), (14, 0))
        else:
            p["feet"] = ((-14, 0), (14 + 24 * kick, -10 * kick))
        p["lean"] = -4 * kick
    elif k in (2, 3):                             # knee slaps
        lift = math.sin(math.pi * f)
        if k == 2:
            p["feet"] = ((-6 + 8 * lift, -26 * lift), (14, 0))
            p.update(front_hand=between(HIPS_F, (-10, -56), lift), front_grip="open")
            slap = (4.0, -50.0)
        else:
            p["feet"] = ((-14, 0), (18 + 6 * lift, -26 * lift))
            p.update(back_hand=between(HIPS_B, (30, -56), lift), back_grip="open", back_front=lift > 0.3)
            slap = (28.0, -50.0)
        p["y"] = -4 * lift
        if 0.4 < f < 0.8:
            front.append(lambda cv, s=slap, a=1 - ramp(f, 0.4, 0.8): [art.sparkle(cv, s[0] + dx, s[1] + dy, 6, (255, 250, 220), LINE, a)
                                                                       for dx, dy in ((-10, -8), (12, -6))])
    elif k == 4:                                  # a clap in front of him
        up = math.sin(math.pi * f)
        p.update(front_hand=between(HIPS_F, (-2, -100), up), back_hand=between(HIPS_B, (16, -102), up),
                 back_front=up > 0.4, front_grip="open", back_grip="open", front_elbow=-1, back_elbow=-1, y=-6 * up)
        if 0.45 < f < 0.85:
            front.append(lambda cv, a=1 - ramp(f, 0.45, 0.85): [
                art.sparkle(cv, 6 + 34 * math.cos(r), -104 + 22 * math.sin(r), 7, (255, 250, 220), LINE, a) for r in (0.6, 2.4, 4.4)])
        p["crow_flap"] = math.sin(2 * math.pi * t / 0.15) * up
    elif k == 5:                                  # a heel click in the air
        up = math.sin(math.pi * f)
        p.update(y=-26 * up, feet=((-4 + 6 * up, -6 * up), (4 + 6 * up, -8 * up)), lean=-6 * up,
                 front_hand=between(HIPS_F, (-60, -116), up), front_grip="open", back_hand=between(HIPS_B, (62, -112), up),
                 back_grip="open", back_front=up > 0.4)
        if 0.35 < f < 0.75:
            front.append(lambda cv, a=1 - ramp(f, 0.35, 0.75), y=-26 * up: art.sparkle(cv, 10, -10 + y, 9, (255, 236, 140), LINE, a))
    elif k == 6:                                  # a quick turn about
        p.update(flip=0.3 < f < 0.7, y=-10 * math.sin(math.pi * f), lean=0.0)
    else:                                         # a fist in the air, and his hat pops up: yee-haw!
        pump = math.sin(math.pi * min(1.0, f * 1.1))
        pop = math.sin(math.pi * ramp(f, 0.1, 0.8))
        p.update(hat_lift=34 * pop, hat_tip=-0.5 * pop, front_hand=between(HIPS_F, (-50, -142), pump), front_grip="fist",
                 front_elbow=-1, y=-6 * pump, crow_kind="caw" if pop > 0.3 else "sit", crow_hop=0.0, crow_flap=0.8 * pop * math.sin(t * 40))
        if f > 0.15:
            front.append(lambda cv, a=bump(f, 0.15, 0.15, 0.35, 0.3): [
                art.sparkle(cv, dx, dy, 8 + 2 * (k % 2), (255, 236, 140), LINE, a)
                for k, (dx, dy) in enumerate(((-90, -250), (110, -268), (-70, -150), (100, -160)))])
    # Dust where a foot comes down.
    land = (k in (0, 1, 2, 3, 5)) and 0.85 < f
    if land:
        fx = p["feet"][0][0] if k in (0, 2) else p["feet"][1][0] if k in (1, 3) else 0.0
        back.append(lambda cv, fx=fx, a=1 - ramp(f, 0.85, 1.0): dust(cv, fx + 6, -6, 10, a * 0.9, seed=k))
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


# ---- Straw Storm: windmill arms, a burst of straw, and stuffing it all back in
CHAFF = [dict(t0=0.6 + 0.1 * (i % 9) if i < 9 else 1.5, ang=rnd(i, 40) * 360, speed=110 + 120 * rnd(i, 41),
              spin=(rnd(i, 42) - 0.5) * 900, rest=-4 - 6 * rnd(i, 43), home=(-6 + 24 * rnd(i, 44), -112 + 6 * rnd(i, 45)))
         for i in range(30)]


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
    a burst, and he slumps, half his stuffing gone, dizzy; he gathers it all up and stuffs it
    back into his collar, and is himself again: ta-da!"""
    p = dict(eyes="happy", mouth="grin", crow=0.0, crow_kind="sit")
    front, back = [], []
    spin_in = smooth(t, 0.0, 0.25) * (1 - smooth(t, 1.45, 1.55))
    if t < 1.55:
        theta = 2 * math.pi * (0.7 * t + 0.55 * t * t)
        fs, bs = front_shoulder(BASE), back_shoulder(BASE)
        r = 40.0
        fa = math.radians(104) - theta
        ba = math.radians(104) - theta + math.pi * smooth(t, 0.0, 0.25)
        fh = (fs[0] + r * math.cos(fa), fs[1] + r * math.sin(fa))
        bh = (bs[0] + r * math.cos(ba), bs[1] + r * math.sin(ba))
        p.update(front_hand=(lerp(REST_F[0], fh[0], spin_in), lerp(REST_F[1], fh[1], spin_in)),
                 back_hand=(lerp(REST_B[0], bh[0], spin_in), lerp(REST_B[1], bh[1], spin_in)),
                 front_elbow=1 if math.sin(fa) > 0 else -1, back_elbow=1 if math.sin(ba) > 0 else -1, back_front=math.cos(ba) > 0.3,
                 lean=5 * math.sin(theta), tilt=-5 * math.sin(theta), y=-3 * abs(math.sin(theta)),
                 straw=10 * math.sin(theta * 2), rope=6 * math.sin(theta), eyes="squint" if t > 1.0 else "happy",
                 mouth="grin" if t < 1.0 else "open")
    slump = smooth(t, 1.5, 1.65) * (1 - smooth(t, 2.65, 3.25))
    if t >= 1.5 and t < 3.4:
        wob = math.sin(2 * math.pi * t / 0.7) * smooth(t, 1.6, 1.9) * (1 - smooth(t, 2.4, 2.7))
        p.update(squash=0.12 * slump - 0.05 * bump(t, 3.1, 0.12, 0.0, 0.2), crouch=10 * slump, lean=8 * wob, tilt=10 * wob,
                 front_hand=between(REST_F, (-34, -50), slump), back_hand=between(REST_B, (36, -52), slump),
                 eyes="spiral" if slump > 0.6 and t < 2.65 else "wide", mouth="wavy" if t < 2.65 else "o",
                 straw=-6 * slump)
        if t > 2.55:                               # gathering it up: hands at his collar
            g = smooth(t, 2.55, 2.85) * (1 - smooth(t, 3.15, 3.4))
            p.update(front_hand=(lerp(p["front_hand"][0], -14, g), lerp(p["front_hand"][1], -108, g)), front_elbow=-1,
                     back_hand=(lerp(p["back_hand"][0], 26, g), lerp(p["back_hand"][1], -110, g)), back_front=g > 0.4, back_elbow=-1,
                     front_grip="fist", back_grip="fist")
    if t >= 3.4:                                   # ta-da!
        u = bump(t, 3.4, 0.15, 0.25, 0.2)
        p.update(front_hand=between(REST_F, (-66, -118), u), back_hand=between(REST_B, (70, -116), u),
                 front_grip="open", back_grip="open", front_elbow=-1, back_elbow=-1, back_front=u > 0.4, eyes="happy", mouth="grin")
        for k, (dx, dy) in enumerate(((-96, -150), (108, -170), (-60, -250), (90, -260))):
            front.append(lambda cv, dx=dx, dy=dy, a=u, k=k: art.sparkle(cv, dx, dy, 9 + 3 * (k % 2), (255, 246, 200), LINE, a, rot=20 * k))
    # The crow: off the hat at the burst, and back.
    if 1.5 <= t < 2.9:
        u = smooth(t, 1.5, 2.9)
        x = 6 + 70 * math.sin(math.pi * u) * math.cos(3 * math.pi * u)
        y = -290 - 70 * math.sin(math.pi * u)
        facing = 1 if math.cos(3 * math.pi * u) < 0 else -1
        front.append(lambda cv, x=x, y=y, f=facing: crow(cv, x, y, 1.0, "fly", f, math.sin(2 * math.pi * t / 0.16)))
        p["crow"] = None
    elif t >= 2.9:
        p.update(crow_hop=6 * bump(t, 2.9, 0.0, 0.0, 0.15))
    # The straw: from his cuffs while he spins, then the burst from his collar.
    for i in range(len(CHAFF)):
        origin = (-6.0, -112.0) if i >= 9 else ((-60.0, -80.0) if i % 2 else (64.0, -84.0))
        at = chaff_at(i, t, origin)
        if at is not None:
            x, y, angle = at
            (front if i % 3 else back).append(lambda cv, x=x, y=y, angle=angle: chaff(cv, x, y, angle, 11))
    if 1.48 <= t < 1.75:
        front.append(lambda cv, a=1 - smooth(t, 1.56, 1.75), r=22 + 20 * smooth(t, 1.48, 1.6): magic_puff(cv, 4, -112, r, a, seed=3))
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


# ---- Harvest Moon: a waltz with a pumpkin under the moon
LEAVES = [dict(phase=rnd(i, 50), r=90 + 60 * rnd(i, 51), h=-60 - 200 * rnd(i, 52), speed=0.12 + 0.08 * rnd(i, 53),
               size=9 + 5 * rnd(i, 54), colour=AUTUMN[i % 4]) for i in range(11)]
HOLD_F, HOLD_B = (8.0, -78.0), (58.0, -80.0)      # his hands, holding the pumpkin out in front of him
PUMPKIN_HELD = (34.0, -58.0)                       # where it sits, held (the middle of its bottom)


def harvest_moon(t):
    """Harvest Moon, about ten seconds: the big orange moon rises and leaves start to swirl. He
    holds out his hands, a pumpkin pops into them, and it lights up with a friendly face. He
    waltzes with it, twirls, throws it up and catches it while his crow flies loops round him;
    then it bursts into leaves, he tips his hat to the moon, and the moon goes down."""
    p = dict(mouth="smile", crow=0.0, crow_kind="sit")
    front, back = [], []
    sky = smooth(t, 0.0, 1.2) * (1 - smooth(t, 8.9, 9.8))
    back.append(lambda cv, a=sky, rise=smooth(t, 0.0, 1.4) - smooth(t, 8.9, 9.9): moon(cv, -118, -224 - 104 * rise, 54, a))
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
        p.update(look=(-0.7 * wonder, -1.0 * wonder), tilt=-6 * wonder, eyes="sparkle", mouth="o",
                 crow_look=-1.0, crow_face=-1 if 0.5 < t < 1.4 else 1)
    # Hands out, and the pumpkin pops in.
    hold = smooth(t, 1.2, 1.5) * (1 - smooth(t, 8.3, 8.6))
    size = 0.0
    if hold > 0:
        p.update(front_hand=between(REST_F, HOLD_F, hold), front_grip="hold",
                 back_hand=between(REST_B, HOLD_B, hold), back_grip="hold",
                 front_elbow=-1, back_elbow=1)
        size = smooth(t, 1.45, 1.75) + 0.12 * bump(t, 1.75, 0.08, 0.0, 0.15)
    lit = smooth(t, 1.95, 2.3)
    if 1.35 <= t < 1.8:
        front.append(lambda cv, a=1 - smooth(t, 1.55, 1.8), r=18 + 16 * smooth(t, 1.35, 1.5): magic_puff(cv, 34, -80, r, a, seed=5))
    if 1.95 <= t < 2.6:
        front.append(lambda cv, a=bump(t, 1.95, 0.15, 0.2, 0.3): [art.sparkle(cv, 34 + dx, -100 + dy, 8, (255, 240, 180), LINE, a)
                                                                 for dx, dy in ((-30, -10), (34, -20), (2, -44))])
        p.update(eyes="happy", mouth="grin")
    # The waltz: one-two-three, swaying, and a twirl.
    waltz = smooth(t, 2.4, 2.8) * (1 - smooth(t, 6.3, 6.6))
    if waltz > 0:
        beat = (t - 2.4) / 0.5
        f = beat - int(beat)
        sway = math.sin(math.pi * (t - 2.4) / 1.5)
        step = int(beat) % 3
        lift = math.sin(math.pi * f) * (1 if step == 0 else 0.5)
        p.update(lean=6 * sway * waltz, tilt=-5 * sway * waltz, y=-5 * lift * waltz, eyes="happy" if 3.0 < t < 6.0 else "open",
                 feet=((-14 + 10 * sway * waltz, -6 * lift * waltz * (step != 1)),
                       (14 + 10 * sway * waltz, -6 * lift * waltz * (step == 1))),
                 flip=(4.15 < t < 4.4) or (4.65 < t < 4.9), straw=6 * sway, rope=5 * sway)
    # Thrown up while he twirls, and caught.
    toss = 0.0
    if 6.4 <= t < 7.7:
        toss = math.sin(math.pi * ramp(t, 6.55, 7.35)) if 6.55 <= t < 7.35 else 0.0
        throw = bump(t, 6.4, 0.15, 0.0, 0.15) + bump(t, 7.3, 0.12, 0.0, 0.2)
        p.update(y=-6 * throw, flip=6.75 < t < 7.1, eyes="wide" if 6.6 < t < 7.3 else "happy", mouth="o" if 6.6 < t < 7.3 else "grin",
                 look=(0.2, -1.0 * toss))
        if toss > 0:
            p.update(front_hand=(-50, -128), back_hand=(64, -124), front_grip="open", back_grip="open", back_front=True, back_elbow=-1)
    px, py = PUMPKIN_HELD[0] - 24 * toss, PUMPKIN_HELD[1] - 290 * toss
    if size > 0 and toss > 0:
        front.append(lambda cv, px=px, py=py, s=size, sp=360 * ramp(t, 6.55, 7.35): pumpkin(cv, px, py, 24, lit, s, sp))
    elif size > 0:
        p["held"] = (lambda cv, px=px, py=py, s=size: pumpkin(cv, px, py, 24, lit, s))
    # Into a swirl of leaves.
    if 8.3 <= t < 8.9:
        u = ramp(t, 8.3, 8.9)
        front.append(lambda cv, r=22 + 30 * u, a=1 - u: magic_puff(cv, 34, -80, r, a, seed=8))
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.3
            front.append(lambda cv, a=a, k=k, u=u: maple_leaf(cv, 34 + 90 * u * math.cos(a), -80 + 70 * u * math.sin(a) - 20 * u,
                                                             10, 300 * u + 40 * k, AUTUMN[k % 4], 1 - u ** 2))
    # A tip of the hat to the moon.
    bow = bump(t, 8.6, 0.35, 0.5, 0.45)
    if bow > 0:
        # A bow to the moon (behind him, so he turns to it), one hand on his belly, the other out.
        p.update(hat_tip=bow, flip=bow > 0.25, lean=12 * bow, nod=4 * bow, front_hand=between(REST_F, (-6, -78), bow),
                 front_elbow=-1, back_hand=between(REST_B, (66, -86), bow), back_grip="open",
                 eyes="happy", mouth="smile")
    # The crow: off the hat, loops round him, and home again.
    if 2.6 <= t < 6.4:
        u = (t - 2.6) / 3.8
        a = 2 * math.pi * 2 * smooth(u, 0.0, 1.0)
        # Round him twice, starting and ending on the top of his hat.
        x = 110 * math.sin(a) * smooth(u, 0.0, 0.1)
        y = -200 - 60 * math.cos(a) * smooth(u, 0.0, 0.1)
        x, y = between(CROWN_TOP, (x, y), smooth(u, 0.0, 0.12))
        if u > 0.88:
            x, y = between((x, y), CROWN_TOP, smooth(u, 0.88, 1.0))
        facing = 1 if math.cos(a) > 0 else -1
        item = (lambda cv, x=x, y=y, f=facing: crow(cv, x, y, 1.0, "fly", f, math.sin(2 * math.pi * t / 0.2)))
        (back if math.cos(a) < -0.2 and 0.15 < u < 0.85 else front).append(item)
        p["crow"] = None
    p["front"] = tuple(front)
    p["back"] = tuple(back)
    return p


def carried(t):
    """Picked up: floppy as a rag, arms and legs dangling and swinging, straw falling out of
    his boots, his crow flapping in alarm."""
    w = 2 * math.pi * t / 0.4
    front = []
    for k in range(2):
        u = ((t / 0.4) + k * 0.5) % 1.0
        front.append(lambda cv, u=u, k=k: chaff(cv, (-14 if k else 20) + 5 * math.sin(u * 7), -4 + 14 * u, 70 + 160 * u, 10, 1 - u * u))
    return dict(eyes="wide", mouth="wavy", lean=5 * math.sin(w), tilt=-7 * math.sin(w + 0.7),
                front_hand=(-42 + 8 * math.sin(w + 0.4), -58 + 4 * math.cos(w)),
                back_hand=(44 - 8 * math.sin(w + 0.4), -60 - 4 * math.cos(w)),
                feet=((-10 + 7 * math.sin(w + 0.5), -6 - 3 * max(0.0, math.sin(w))),
                      (16 - 7 * math.sin(w + 0.5), -5 - 3 * max(0.0, -math.sin(w)))),
                straw=8 * math.sin(w), rope=6 * math.sin(w), twine=4 * math.sin(w), brim=4 * math.sin(w),
                crow=0.0, crow_kind="caw", crow_flap=math.sin(4 * w), crow_hop=6 + 3 * math.sin(2 * w), front=tuple(front))


def falling(t):
    """Dropping through the air: arms up, his hat lifting off his head, straw blown up, his
    crow flapping to keep up."""
    w = 2 * math.pi * t / 0.24
    return dict(eyes="wide", mouth="o", squash=-0.04, front_hand=(-48, -146 + 4 * math.sin(w)), back_hand=(60, -144 - 4 * math.sin(w)),
                back_front=True, front_elbow=-1, back_elbow=-1, front_grip="open", back_grip="open",
                feet=((-18, -10), (18, -6)), hat_lift=12 + 3 * math.sin(w), brim=-10 + 2 * math.sin(w), straw=-10 + 3 * math.sin(w),
                crow=0.0, crow_kind="fly", crow_flap=math.sin(w), crow_hop=10 + 4 * math.sin(w))


def prepare(poses, fps, loops):
    """Follow-through: the hat brim, the straw, the rope's ends and the twine trail behind his
    movements and settle after them."""
    vx = art.motion(poses, "x", fps, loops)
    vy = art.motion(poses, "y", fps, loops)
    for p, a, b in zip(poses, vx, vy):
        p["_vx"], p["_vy"] = a * (-1 if p.get("flip") else 1), b
    springs = {
        "brim": (lambda p, i: p.get("brim", 0.0) - 0.07 * p["_vy"], 2.6, 0.28),
        "straw": (lambda p, i: p.get("straw", 0.0) - 0.08 * p["_vx"] + 0.03 * p["_vy"], 3.2, 0.32),
        "rope": (lambda p, i: p.get("rope", 0.0) - 0.06 * p["_vx"], 2.4, 0.30),
        "twine": (lambda p, i: p.get("twine", 0.0) - 0.05 * p["_vx"] + 0.03 * p["_vy"], 3.6, 0.35),
    }
    return art.follow(poses, fps, loops, springs)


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
}

SHOWCASE = [
    # The picture in the README (docs/scarecrow.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 2.8, None),
    ("Hay Shake (every dance move)", "dance", 0.25, (230, 170, 70)),
    ("Hoedown", "dance_hoedown", 3.85, (210, 110, 60)),
    ("Straw Storm", "dance_straw_storm", 1.75, (200, 160, 80)),
    ("Harvest Moon", "dance_harvest_moon", 4.6, (240, 130, 50)),
    ("Sitting with his crow", "sit", 2.9, None),
    ("Napping", "sleep", 2.0, None),
]


def preview(out, poses, density=0.8):
    """Draws `poses` side by side on a dark floor, for checking the look."""
    from PIL import Image
    frames = [Image.fromarray(render(pz, density), "RGBA") for pz in poses]
    page = Image.new("RGBA", (sum(f.width for f in frames), frames[0].height), (52, 50, 84, 255))
    x = 0
    for f in frames:
        page.alpha_composite(f, (x, 0))
        x += f.width
    page.convert("RGB").save(out)
    print(out, page.size)


def main():
    if "--showcase" in sys.argv:
        art.showcase(PACK.parent.parent / "docs" / "scarecrow.png", SHOWCASE, CLIPS, render, VIEW, {"crow": None},
                     prepare=prepare)
        return
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        preview(out, [{}, {"eyes": "happy", "mouth": "grin", "crow": "brim", "crow_kind": "caw"},
                      {"eyes": "half", "mouth": "o", "tilt": 8, "crow_kind": "sleep"}])
        return
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    art.build_pack(PACK, "Scarecrow", CLIPS, render, VIEW, DENSITY, {"crow": None}, 172, prepare=prepare, only=only,
                   sheet=HERE / "sheet.png" if "--sheet" in sys.argv else None)


if __name__ == "__main__":
    main()
