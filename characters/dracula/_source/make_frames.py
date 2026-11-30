#!/usr/bin/env python3
"""Makes Dracula, the vampire count, out of his picture, and builds every animation in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py fish_hold fish_reel     # only the fishing clips
    python3 make_frames.py --showcase      # draws docs/dracula.png, the picture in the README
    python3 make_frames.py --preview out.png idle 1.5 2.0 2.5     # moments of a clip, side by side
    python3 make_frames.py --parts parts.png                      # the picture cut into its parts
    python3 make_frames.py --outlines cut.png                     # the picture with every part's outline on it

Count Dracula is the character of Bram Stoker's novel, which is in the public domain. This
Dracula is one picture, reference.jpg: a drawing of him standing and waving, made with an AI
image generator and supplied by the project's author. It is not kept in the repository: to
rebuild him, put it in this folder (check_picture() says which file it must be). Every frame
of every clip is that
drawing, moved: this script lifts him off the paper, cuts him into parts along the drawn
lines (head, eyes, brows, mouth, collar, coat, arms, legs, cape), paints in what each part
hid, and poses the parts like a paper puppet, bending them softly so nothing shows a seam.
The tools for all of that are in tools/paper_puppet.py. His bats, the smoke and the moon are
not in the picture; they are painted here in its style.

Each clip is a function of time that returns a pose; layers() turns a pose into the things
to draw. The cape follows his movements on a spring. In the two fishing clips he holds a rod
that the app draws: his right palm stays on the clip's grip point (POINTS) in every frame.

Needs numpy and pillow. This folder starts with "_", so the app does not load anything
from it, and it is not part of the builds.
"""
import hashlib
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.path.insert(0, str(PACK.parent.parent / "tools"))
import paper_puppet as art                                        # noqa: E402
from paper_puppet import (Chain, Group, Layer, Lid, Painter, Warp, beyond, both, bump, capsule, disc, free, lerp, matrix,  # noqa: E402
                        oval, ramp, rnd, smooth, smoother, spline, under_curve)

PICTURE = HERE / "reference.jpg"
# The picture Dracula is made from. It is not kept in the repository: to rebuild him, put it here
# (the author has it). Every point of the cut below is measured on that one file, so the script
# stops if the file here is another one. (Copying this script to make a buddy of your own: set
# this to None, or to your picture's SHA-256.)
PICTURE_SHA256 = "5c9817726792add703c6bab5217b25078905d635c9d30f3647a0d6b8548fb982"


def check_picture():
    """Stops, saying why, if the picture is not here or is not the one Dracula was made from."""
    if not PICTURE.exists():
        sys.exit(f"{PICTURE} is missing. The picture Dracula is made from is not kept in the "
                 f"repository: put it here as {PICTURE.name} and run this again (its SHA-256 is "
                 f"{PICTURE_SHA256}).")
    if PICTURE_SHA256 is not None:
        found = hashlib.sha256(PICTURE.read_bytes()).hexdigest()
        if found != PICTURE_SHA256:
            sys.exit(f"{PICTURE} is not the picture Dracula was made from (its SHA-256 is {found}, "
                     f"not {PICTURE_SHA256}): every point of the cut is measured on that one.")

# ---------------------------------------------------------------- the picture, cut into parts
# Points are in the picture's own pixels. Between two plain points an outline follows the
# drawn line; a free() point is reached by a straight cut. A part's outline goes round the
# WHOLE part, the bits hidden behind the parts in front of it included.
FLOOR = 941.0                             # where his soles are
CENTRE = 518.0                            # the point between his feet
NECK = (500.0, 532.0)
SHOULDER_L, SHOULDER_R = (400.0, 592.0), (625.0, 605.0)
WRIST_R = (735.0, 572.0)
WRIST_L = (338.0, 688.0)
HIP_L, HIP_R = (455.0, 770.0), (585.0, 770.0)
TALL = FLOOR - 73.0                       # how tall he stands, in picture units

EYES = {
    # For each eye: the middle of the iris and its size, the top of the opening (the lower
    # edge of the upper lash line) and the lower lid, corner to corner.
    "eye_l": dict(iris=(400.0, 388.0), r=32.0,
                  lid=[(356, 398), (360, 384), (366, 373), (376, 364), (388, 359), (400, 357), (412, 358), (422, 363), (430, 372),
                       (435, 384), (437, 396)],
                  low=[(356, 398), (364, 409), (376, 418), (390, 423), (402, 424), (416, 423), (428, 417), (435, 408), (437, 396)]),
    "eye_r": dict(iris=(570.0, 388.0), r=32.0,
                  lid=[(528, 398), (530, 384), (535, 373), (543, 364), (555, 359), (570, 356), (585, 357), (598, 361), (610, 369),
                       (619, 380), (624, 392), (625, 399)],
                  low=[(528, 398), (536, 410), (548, 419), (562, 424), (574, 426), (590, 424), (604, 419), (616, 410), (625, 399)]),
}
BROW_L, BROW_R = (394.0, 312.0), (570.0, 311.0)          # the middle of each brow
MOUTH = (490.0, 458.0)

INK = {
    # Outlines the parts would have had where they were hidden: drawn on the painted-in bits.
    "head": [[(540, 538), (577, 535), (602, 528), (624, 517), (644, 500), (655, 482), (661, 462), (666, 447), (690, 452)]],
    "mantle": [[(301, 408), (345, 388), (420, 372), (500, 366)]],
    "collar_r": [[(600, 372), (690, 392), (746, 414)]],
    "arm_l": [[(410, 700), (420, 640), (432, 600), (420, 575), (395, 565), (370, 578), (350, 610), (326, 652)]],
    "arm_r": [[(722, 546), (690, 543), (660, 548), (640, 552), (615, 562), (598, 580), (590, 605), (596, 632), (615, 652), (640, 648)]],
    "leg_l": [[(413, 800), (404, 770), (410, 738), (470, 728), (513, 735)]],
    "leg_r": [[(513, 735), (580, 728), (640, 738), (646, 770), (624, 800)]],
    "cape": [[(415, 862), (460, 864), (505, 864)], [(545, 863), (590, 865), (628, 866)]],
}


def cut_picture():
    """The figure of the picture, and the Cut that splits it into parts (the one in front first)."""
    fig = art.lift(PICTURE, inside=(500, 700), shadow_top=868, holes=[(695, 533)])
    cut = art.Cut(fig)
    red = fig.redder()
    # -- the face: each feature with a soft edge in the skin round it
    cut.part("brow_l", [free(342, 328), free(348, 306), free(368, 291), free(400, 284), free(428, 290), free(445, 310), free(445, 336),
                        free(424, 337), free(408, 327), free(386, 325), free(362, 335)], soft=1.6)
    cut.part("brow_r", [free(512, 336), free(514, 308), free(536, 291), free(570, 284), free(602, 291), free(624, 310), free(628, 333),
                        free(606, 334), free(590, 330), free(560, 325), free(536, 335)], soft=1.6)
    cut.part("eye_l", [free(352, 368), free(362, 353), free(378, 344), free(396, 339), free(412, 340), free(428, 348), free(438, 360),
                       free(441, 380), free(440, 400), free(435, 418), free(418, 428), free(400, 430), free(380, 427), free(364, 420),
                       free(354, 402)], soft=1.6)
    cut.part("eye_r", [free(526, 380), free(530, 362), free(542, 350), free(556, 342), free(574, 338), free(592, 338), free(608, 343),
                       free(620, 354), free(629, 370), free(630, 392), free(626, 408), free(612, 422), free(592, 430), free(570, 432),
                       free(550, 428), free(536, 418), free(528, 400)], soft=1.6)
    cut.part("mouth", [free(434, 448), free(446, 443), free(470, 456), free(500, 458), free(522, 446), free(530, 434), free(541, 436),
                       free(540, 452), free(530, 470), free(522, 486), free(508, 484), free(490, 476), free(466, 472), free(444, 462)],
             soft=1.6)
    cut.part("nose", [free(452, 404), free(466, 396), free(482, 400), free(486, 416), free(478, 430), free(462, 432), free(452, 420)],
             soft=2.0)
    # -- the right wing of the collar, folded forward over his jaw
    cut.part("flap", [(634, 437), (621, 462), (607, 485), (590, 505), (570, 522), (551, 535), (536, 547), (524, 559),
                      (560, 553), (600, 547), (640, 541), (655, 540), (700, 522), (730, 507), (777, 465),
                      (767, 462), (730, 462), (700, 455), (690, 452), (660, 448)])
    cut.part("head", [(301, 407), (311, 420), (320, 429), (331, 439), (337, 443), (341, 462), (347, 482), (358, 500), (378, 517),
                      (400, 528), (425, 535), (455, 540), (485, 542), (515, 541), (540, 538),
                      free(577, 535), free(602, 528), free(624, 517), free(644, 500), free(655, 482), free(661, 462),
                      free(666, 447), free(690, 452), (711, 448), (726, 441), (737, 429), (746, 414),
                      free(850, 380), free(900, 20), free(120, 20), free(120, 400), free(200, 300), free(286, 392)])
    # -- the inside of the collar's right wing, behind his ear
    cut.part("collar_r", [free(690, 400), free(800, 400), free(800, 470), free(700, 470)],
             whole=[free(600, 372), free(690, 388), free(750, 408), free(795, 440), free(800, 470), free(640, 470), free(600, 440)])
    # -- the rest of the collar and the cape over his shoulders, pinned by the brooch
    cut.part("mantle", [free(200, 430), free(285, 395), free(296, 402), free(345, 384), free(420, 368), free(500, 362), free(545, 400),
                        free(540, 530), free(531, 553), (536, 556), (560, 553), (600, 547), (640, 541), (655, 540), free(692, 539),
                        (705, 545), (700, 548), (680, 558), (660, 574), (640, 588), (620, 597), (600, 601),
                        (580, 601), (560, 597), (545, 590), (521, 577), (516, 590), (500, 597), (484, 590), (479, 577),
                        (460, 583), (440, 590), (420, 600), (400, 611), (380, 617), (360, 626), (340, 640), (322, 655),
                        free(285, 632), free(240, 610)])
    # -- the tailcoat, waistcoat and jabot
    cut.part("torso", [free(420, 560), free(600, 560), free(632, 596), free(640, 648), (641, 700), (645, 745), (655, 790), (662, 822),
                       (640, 808), (610, 780), (585, 745), (568, 735), (545, 757), (500, 736), (462, 752), (438, 735),
                       (430, 752), (418, 777), (402, 800), (386, 817), (390, 790), (397, 745), (397, 700), (398, 660), (400, 612),
                       free(400, 590)], soft_at=[((632, 596), (640, 648), 4.0)])
    # -- the arms: a sleeve each, and the white cuff and glove found by their brightness
    cut.part("arm_l", [free(395, 565), free(420, 575), free(432, 600), free(420, 640), free(410, 700), free(397, 702),
                       (385, 706), (360, 708), free(340, 700), free(322, 668), (326, 652), free(350, 610), free(370, 578)],
             also=cut.blob([(330, 690), (300, 715)], avoid=red), avoid=red)
    cut.part("arm_r", [free(598, 580), free(615, 562), free(640, 552), free(660, 548), free(690, 540), free(726, 538), free(748, 607),
                       (740, 620), (720, 632), (700, 640), (680, 645), (660, 648), (640, 648), free(615, 652), free(596, 632),
                       free(590, 605)],
             also=cut.blob([(745, 560), (760, 540), (725, 535), (757, 592)],
                           avoid=red | cut.area([(736, 607), (776, 598), (800, 650), (742, 650)])))
    # -- the legs
    cut.part("leg_l", [free(470, 728), free(513, 735), free(513, 786), (505, 790), (502, 812), (500, 850), (500, 893),
                       free(505, 950), free(380, 950), free(385, 890), free(419, 866), (417, 840), (413, 800),
                       free(404, 770), free(410, 738)], soft_at=[((513, 742), (513, 772), 2.5)])
    cut.part("leg_r", [free(513, 735), free(580, 728), free(640, 738), free(646, 770), (624, 800), (622, 840), free(623, 866),
                       free(665, 890), free(665, 950), free(540, 950), free(551, 893), (546, 860), (538, 838), (530, 812),
                       (523, 793), free(513, 786)], soft_at=[((513, 742), (513, 772), 2.5)],
             whole=[free(462, 728), free(580, 728), free(580, 782), free(462, 782)])     # it carries on under the other leg's hip
    # -- the cape is everything else; behind the others it carries on as one sheet of lining
    cut.rest("cape", whole=[[free(296, 628), free(400, 585), free(640, 585), free(748, 607), free(790, 700), free(700, 866),
                             free(628, 866), free(545, 863), free(505, 864), free(415, 862), free(330, 850), free(250, 700)]])
    cut.settle()
    cut.tidy()
    return fig, cut


check_picture()
FIG, CUT = cut_picture()
S = {name: CUT.sprite(name, ink=[spline(line, n=8) for line in INK.get(name, [])]) for name in CUT.names}
GRAIN = art.grain_tile(FIG, (660, 700, 724, 764))          # a plain patch of the cape's lining
LINE = tuple(float(v) for v in CUT.ink_colour)


# ---------------------------------------------------------------- things painted in the picture's style
def paint(box):
    return Painter(box, ink=LINE, grain=GRAIN)


def paint_mouths():
    """Mouths the picture does not have: wide open, a small "o", and a frown. All keep a fang."""
    out = {}
    inside, tongue, tooth = (126, 28, 46), (236, 122, 132), (255, 252, 250)
    p = paint((425, 425, 555, 505))
    pts = spline([(452, 447), (470, 452), (500, 452), (527, 443), (523, 468), (500, 485), (474, 479), (456, 464)], closed=True, n=6)
    m = p.shape(pts, inside, line=5.0, shade=0.25, glow=0)
    p.shape(oval(492, 481, 20, 11), tongue, line=0, shade=0.1, glow=0.1, within=m)
    for fx in (468, 513):
        p.shape([(fx - 6, 449), (fx + 6, 449), (fx, 466)], tooth, line=3.0, shade=0.1, glow=0)
    out["open"] = p.sprite()
    p = paint((455, 435, 530, 500))
    m = p.shape(oval(491, 464, 12, 14), inside, line=4.6, shade=0.2, glow=0)
    p.shape(oval(491, 473, 8, 5), tongue, line=0, shade=0, glow=0.1, within=m)
    out["o"] = p.sprite()
    p = paint((430, 430, 550, 500))
    p.stroke(spline([(448, 470), (468, 460), (492, 457), (516, 461), (532, 471)], n=8), 5.2)
    p.shape([(512, 462), (523, 465), (516, 479)], tooth, line=3.0, shade=0.1, glow=0)
    out["frown"] = p.sprite()
    return out


def paint_bat(body, wing, inner, eyes):
    """A small round bat in three pieces (its body and a wing each side), so the wings can
    flap. It is painted about (0, 0), 48 units across its body."""
    b = paint((-40, -52, 40, 40))
    for side in (-1, 1):
        b.shape([(side * 8, -18), (side * 20, -46), (side * 30, -12)], body, line=5.0)
        b.shape([(side * 13, -20), (side * 20, -36), (side * 25, -16)], inner, line=0, shade=0.1, glow=0, alpha=0.8)
    b.shape(oval(0, 0, 25, 23), body, line=5.5)
    for side in (-1, 1):
        b.shape(oval(side * 9.5, -4, 4.6, 5.4), eyes, line=0, shade=0, glow=0)
        b.shape(oval(side * 9.5 + 1.2, -5.6, 1.6, 1.6), (255, 255, 255), line=0, shade=0, glow=0)
    b.stroke(spline([(-7, 8), (0, 12), (7, 8)], n=5), 2.8)
    b.shape([(2, 10), (8, 9), (5, 17)], (255, 252, 250), line=1.6, shade=0, glow=0)
    wings = {}
    for side in (-1, 1):
        w = paint((-100, -60, 100, 50))
        pts = [(side * 14, -10), (side * 44, -30), (side * 90, -20), (side * 74, 0), (side * 62, -8), (side * 52, 16),
               (side * 38, 4), (side * 18, 16)]
        m = w.shape(pts, wing, line=5.5, shade=0.3)
        w.shape([(side * 16, -8), (side * 44, -24), (side * 54, 0), (side * 20, 12)], inner, line=0, shade=0.2, glow=0, alpha=0.7, within=m)
        w.stroke([(side * 16, -8), (side * 44, -26), (side * 62, -8)], 3.0, alpha=0.8, within=m)
        wings[side] = w.sprite()
    return dict(body=b.sprite(), left=wings[-1], right=wings[1])


def paint_puff(seed):
    """A cartoon cloud of smoke: overlapping round puffs with one outline round them all."""
    p = paint((-130, -110, 130, 110))
    blobs = []
    for i in range(7):
        a = 2 * math.pi * (i / 7 + rnd(seed, i) * 0.1)
        d = 52 + 18 * rnd(seed, i + 9)
        blobs.append(oval(d * math.cos(a), d * math.sin(a) * 0.8, 40 + 16 * rnd(seed, i + 3), 36 + 14 * rnd(seed, i + 5)))
    blobs.append(oval(0, 0, 62, 56))
    cloud = None
    for b in blobs:
        m = p.mask(b)
        cloud = m if cloud is None else art.np.maximum(cloud, m)
    solid = cloud > 0.5
    p.lay(art.gauss(solid.astype("float32"), 1.2), LINE)
    inner = art.gauss(art.grow(solid, -int(3.0 * p.ss)).astype("float32"), 1.2)
    p.lay(inner, (238, 232, 246))
    for b in blobs[:-1]:
        p.soft([(x + 9, y + 11) for x, y in b], (196, 186, 218), blur=5, alpha=0.32, within=inner)
    return p.sprite()


def paint_moon():
    """A crescent moon; its glow is a separate sprite, so that it can be drawn softer."""
    g = paint((-150, -150, 150, 150))
    g.soft(oval(0, 0, 76, 76), (255, 244, 196), blur=20, alpha=0.5)
    p = paint((-90, -90, 90, 90))
    disc_ = p.mask(oval(0, 0, 70, 70))
    bite = p.mask(oval(32, -14, 63, 63))
    crescent = art.np.clip(disc_ - bite, 0, 1)
    solid = crescent > 0.5
    p.lay(art.gauss(art.grow(solid, int(3.0 * p.ss)).astype("float32"), 1.2), (150, 124, 78))
    p.lay(art.gauss(solid.astype("float32"), 1.0), (255, 242, 190))
    p.lay(art.gauss(solid.astype("float32"), 1.0) * art.gauss(art.np.roll(solid, (int(6 * p.ss), int(8 * p.ss)), (0, 1)).astype("float32"), 6.0) * 0.5,
          (236, 208, 140))
    return dict(glow=g.sprite(grain=0), moon=p.sprite())


def paint_sparkle(colour=(255, 255, 255), line=3.0):
    """A four-pointed star."""
    p = paint((-34, -34, 34, 34))
    pts = []
    for i in range(8):
        r = 28 if i % 2 == 0 else 7.5
        a = math.radians(i * 45 - 90)
        pts.append((r * math.cos(a), r * math.sin(a)))
    p.shape(pts, colour, line=line, shade=0, glow=0)
    return p.sprite(grain=0.4)


MOUTHS = paint_mouths()
PET = paint_bat((66, 52, 84), (88, 68, 108), (156, 66, 92), (255, 214, 90))             # his little bat
COUNT = paint_bat((48, 36, 60), (62, 46, 78), (170, 34, 60), (255, 70, 96))            # Dracula himself, as a bat
PUFFS = [paint_puff(k) for k in (3, 8)]
MOON = paint_moon()
STAR = paint_sparkle()
TWINKLE = paint_sparkle((240, 220, 255), line=0)

# ---------------------------------------------------------------- from a pose to a frame
BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,   # the whole of him: moved, leaned about his feet, squashed
    gone=0.0,                             # 1: he is not there (he has turned into bats, or a bat); between, he fades
    sit=0.0,                              # 1: sat on the floor, his short legs out in front
    tilt=0.0, nod=0.0, head_x=0.0,        # his head: turned about the neck, moved down, moved sideways
    face=(0.0, 0.0),                      # his features moved on his face: a little of a turn of the head
    shut=0.0, eyes="blink",               # how far his eyes are closed, and how: "blink" or "smile" (^ ^)
    look=(0.0, 0.0),                      # where his eyes look, in picture units
    wide=0.0,                             # 1: eyes wide
    brows=(0.0, 0.0),                     # the brows: raised (units), and knit (degrees)
    mouth="smile", open=1.0,              # "smile" (as drawn), "open", "o", "frown"; how far a painted mouth is open
    arm_r=0.0, hand_r=0.0,                # his right arm about the shoulder (degrees, down is positive); its hand about the wrist
    arm_l=0.0, hand_l=0.0,                # his left arm (out and up is positive); its hand about the wrist
    arm_l_front=False,                    # his left arm in front of his coat instead of behind it
    leg_l=(0.0, 0.0, 0.0), leg_r=(0.0, 0.0, 0.0),   # each leg: moved (x, y) and turned (degrees)
    sway=0.0, flare=0.0, lift=0.0,        # the cape: its hem swung sideways, spread, and lifted
    ripple=0.0, ripple_at=0.0,            # a ripple running down the cape: how big, and where in its cycle (0..1)
    bats=(),                              # (x, y, size, flap -1..1, banked (degrees), kind "pet"/"count", how solid, in front?)
    puffs=(),                             # smoke: (x, y, size, how solid, which)
    stars=(),                             # sparkles: (x, y, size, how solid, turned, kind "star"/"twinkle", in front?)
    moon=None,                            # (x, y, how solid)
    held=1,                               # how many thirtieths of a second each picture is held (3: 10 frames a second)
)

VIEW = (-210.0, -520.0, 1456.0, 1500.0)   # the part of the picture's space a frame can show
DENSITY = 280.0 / TALL                    # saved pixels to a picture unit: he stands 280 pixels tall
SIT_DROP = 74.0                           # how far he comes down to sit
SIT_LEGS = 38.0                           # sitting, how far each leg turns out,
SIT_SHORT = 0.58                          # and how short it is drawn: it points towards us


def body_matrix(p):
    q = p["squash"]
    return matrix(move=(p["x"], p["y"]), rotate=p["lean"], about=(CENTRE, FLOOR), scale=(1 + q * 0.6, 1 - q))


def bat_layers(x, y, size, flap, banked, kind, alpha):
    """A bat at (x, y): `size` is how large (1: 48 units across the body), `flap` from -1
    (wings down) to 1 (wings up), `banked` how far it leans into its turn, in degrees."""
    b = COUNT if kind == "count" else PET
    place = matrix(move=(x, y), rotate=banked, scale=size)
    out = []
    for side, name in ((-1, "left"), (1, "right")):
        turn = matrix(rotate=-side * 34 * flap, about=(side * 14, -4), scale=(1.0, 1.0 - 0.12 * abs(flap)))
        out.append(Layer(b[name], place @ turn, alpha=alpha))
    out.append(Layer(b["body"], place, alpha=alpha))
    return out


def layers(pose):
    """Everything to draw for a pose, back to front."""
    p = {**BASE, **pose}
    back, front = [], []
    if p["moon"]:
        mx, my, ma = p["moon"]
        back += [Layer(MOON["glow"], matrix(move=(mx, my)), alpha=ma), Layer(MOON["moon"], matrix(move=(mx, my)), alpha=ma)]
    for sx, sy, size, alpha, turn, kind, in_front in p["stars"]:
        star = Layer(TWINKLE if kind == "twinkle" else STAR, matrix(move=(sx, sy), rotate=turn, scale=size), alpha=alpha)
        (front if in_front else back).append(star)
    for bx, by, size, flap, banked, kind, alpha, in_front in p["bats"]:
        (front if in_front else back).extend(bat_layers(bx, by, size, flap, banked, kind, alpha))
    for px, py, size, alpha, which in p["puffs"]:
        front.append(Layer(PUFFS[which % len(PUFFS)], matrix(move=(px, py), scale=size), alpha=alpha))
    if p["gone"] >= 1.0:
        return back + front

    sit = p["sit"]
    B = body_matrix(p) @ matrix(move=(0.0, sit * SIT_DROP))
    arm_r = matrix(rotate=p["arm_r"], about=SHOULDER_R)
    arm_l = matrix(rotate=p["arm_l"], about=SHOULDER_L)
    head = B @ matrix(move=(p["head_x"], p["nod"]), rotate=p["tilt"], about=NECK)
    feat = head @ matrix(move=p["face"])

    # The cape hangs from his right arm, so its top follows that arm. Its hem sways, spreads
    # and lifts; sitting, the hem stays on the floor while the rest of him comes down.
    cape = Warp()
    if p["arm_r"]:
        cape.follow(capsule((640, 640), (760, 610), 30, 190), arm_r)
    down = beyond((0, 630), (0, 872))
    sw, fl, up = p["sway"], p["flare"] + 46 * sit, p["lift"] + sit * SIT_DROP * 0.93
    if sw or fl or up:
        cape.follow(both(down, beyond((540, 0), (330, 0))), matrix(move=(sw - fl, -up)))
        cape.follow(both(down, beyond((500, 0), (700, 0))), matrix(move=(sw + fl, -up)))
    if p["ripple"]:
        size, at = p["ripple"], p["ripple_at"]

        def ripple(P, size=size, at=at):
            depth = art.np.clip((P[:, 1] - 640) / 230.0, 0, 1)
            dx = size * depth * art.np.sin(2 * math.pi * (at - P[:, 1] / 210.0))
            return art.np.stack([dx, art.np.zeros_like(dx)], 1).astype("float32")
        cape.flow(ripple)
    # The cloth over his right shoulder lies on the arm.
    mantle = Warp()
    if p["arm_r"]:
        mantle.follow(disc((690, 562), 14, 80), arm_r)
    hand_r = Warp()
    if p["hand_r"]:
        hand_r.follow(beyond((712, 579), (738, 571)), matrix(rotate=p["hand_r"], about=WRIST_R))
    hand_l = Warp()
    if p["hand_l"]:
        hand_l.follow(beyond((352, 672), (332, 696)), matrix(rotate=p["hand_l"], about=WRIST_L))

    def leg(name, hip, how, out):
        dx, dy, turn = how
        return Layer(S[name], B @ matrix(move=(dx, dy), rotate=turn + out * SIT_LEGS * sit, about=hip,
                                         scale=(1 + 0.03 * sit, 1 - (1 - SIT_SHORT) * sit)))

    def eye(name):
        e = EYES[name]
        gaze = Warp()
        if p["look"] != (0.0, 0.0):
            gaze.follow(both(disc(e["iris"], e["r"] * 0.55, e["r"] * 1.3), under_curve(e["lid"], 5.0)), matrix(move=p["look"]))
        grown = matrix(scale=1 + 0.09 * p["wide"], about=e["iris"])
        return Layer(S[name], feat @ grown, Chain(gaze, Lid(e["lid"], e["low"], p["shut"], p["eyes"])))

    def brow(name, middle, side):
        up, knit = p["brows"]
        return Layer(S[name], feat @ matrix(move=(0, -up), rotate=side * knit, about=middle))

    arm_left = Layer(S["arm_l"], B @ arm_l, hand_l)
    out = list(back) + [Layer(S["cape"], B, cape, reach=60), leg("leg_l", HIP_L, p["leg_l"], 1), leg("leg_r", HIP_R, p["leg_r"], -1)]
    if not p["arm_l_front"]:
        out.append(arm_left)
    out += [Layer(S["arm_r"], B @ arm_r, hand_r), Layer(S["torso"], B)]
    if p["arm_l_front"]:
        out.append(arm_left)
    out += [Layer(S["collar_r"], B), Layer(S["mantle"], B, mantle), Layer(S["head"], head), brow("brow_l", BROW_L, 1), brow("brow_r", BROW_R, -1),
            eye("eye_l"), eye("eye_r"), Layer(S["nose"], feat)]
    if p["mouth"] == "smile" or p["open"] < 0.12:
        out.append(Layer(S["mouth"], feat))
    else:
        grow_ = max(0.25, min(1.0, p["open"]))
        out.append(Layer(MOUTHS[p["mouth"]], feat @ matrix(scale=(0.86 + 0.14 * grow_, grow_), about=(MOUTH[0], MOUTH[1] - 10))))
    out.append(Layer(S["flap"], B))
    him = out[len(back):]
    return back + [Group(him, 1.0 - p["gone"])] + front


def render(pose, density=DENSITY):
    """One frame: Dracula in `pose`, as an RGBA array of the whole view."""
    return art.Stage(VIEW, density).render(layers(pose))


# ---------------------------------------------------------------- what Dracula does
REST = 24.0                               # his right arm at rest: held out below the wave of the picture


def blink(t, times, length=0.2):
    """How far the eyes are shut at time t, blinking at each of `times`: shut fast, open slower."""
    for b in times:
        u = (t - b) / length
        if 0.0 <= u < 1.0:
            return smooth(u, 0.0, 0.25) if u < 0.25 else (1.0 if u < 0.5 else 1.0 - smooth(u, 0.5, 1.0))
    return 0.0


def flapping(t, period=0.22):
    return math.sin(2 * math.pi * t / period)


def idle(t):
    """Standing with his cape held out on one arm. He blinks; raises his hand and waves, with a
    smile; and later sweeps his cape out with the other arm, a glint on his fang."""
    p = dict(arm_r=REST, shut=blink(t, (0.8, 4.3, 7.4)))
    hello = bump(t, 1.4, 0.45, 1.25, 0.5)                     # the wave of the picture
    if hello > 0:
        wag = math.sin(2 * math.pi * (t - 1.85) / 0.42) * smooth(t, 1.8, 2.0) * (1 - smooth(t, 2.95, 3.15))
        happy = smooth(t, 1.75, 1.95) * (1 - smooth(t, 3.0, 3.2))
        p.update(arm_r=lerp(REST, -4.0, hello), hand_r=-15 * wag, tilt=4.5 * hello, flare=6 * hello)
        if happy > 0:
            p.update(shut=happy, eyes="smile")
    sweep = bump(t, 5.0, 0.5, 0.7, 0.6)                       # a sweep of the cape
    if sweep > 0:
        p.update(arm_l=46 * sweep, hand_l=-10 * sweep, flare=20 * sweep, tilt=-4 * sweep, look=(-6 * sweep, 0.0),
                 brows=(3 * sweep, 0.0))
        glint = bump(t, 5.55, 0.12, 0.25, 0.2)
        if glint > 0:
            p["stars"] = ((514.0, 470.0, 0.25 + 0.75 * glint, glint, 40 * (t - 5.5), "star", True),)
    return p


def walk(t, period=0.6):
    """A toddling walk: rocking from foot to foot, the cape swinging behind him."""
    w = 2 * math.pi * t / period
    s = math.sin(w)
    up_l, up_r = max(0.0, s) ** 2, max(0.0, -s) ** 2
    return dict(arm_r=REST + 6 + 4 * s, arm_l=10 - 6 * s, lean=2.0 + 2.6 * s, y=-8 * math.sin(w) ** 2,
                leg_l=(-4 * up_l, -24 * up_l, 7 * up_l), leg_r=(4 * up_r, -24 * up_r, -7 * up_r),
                tilt=-2.2 * s, look=(5.0, 0.0), face=(3.0, 0.0), sway=-10 + 9 * math.cos(w), ripple=5.0, ripple_at=t / period)


def pet(x, y, t, banked=0.0, size=0.72, alpha=1.0, front=True, period=0.2):
    """His little bat, flapping, as an entry for a pose's "bats"."""
    return (x, y, size, flapping(t, period), banked, "pet", alpha, front)


def sitting(t):
    """Sat on the floor with his legs out. A little bat flutters down to his hand, they look
    at each other, and it flies off again."""
    p = dict(sit=1.0, arm_r=REST + 6, shut=blink(t, (0.6, 5.3)), arm_l=6.0)
    # The bat comes in from the upper right, lands on his glove at 2.0 s and leaves at 4.0 s.
    hand = (785.0, 633.0)                                     # where it perches: on his glove, when his arm is held up for it
    come, go = smoother(t, 0.9, 2.0), smoother(t, 4.0, 5.0)
    if 0.9 <= t < 5.0:
        if t < 2.0:
            x, y = lerp(980, hand[0], come), lerp(300, hand[1] - 30, come) - 70 * math.sin(math.pi * come)
            p["bats"] = (pet(x, y, t, banked=-12 * (1 - come)),)
        elif t < 4.0:
            p["bats"] = ((hand[0], hand[1] - 30 - 3 * math.sin(2 * math.pi * (t - 2.0) / 1.0), 0.72,
                          0.25 + 0.2 * math.sin(2 * math.pi * (t - 2.0) / 0.5), 0.0, "pet", 1.0, True),)
        else:
            x, y = lerp(hand[0], 1000, go), lerp(hand[1] - 30, 280, go) - 60 * math.sin(math.pi * go)
            p["bats"] = (pet(x, y, t, banked=12 * go),)
        watch = smooth(t, 1.0, 1.6) * (1 - smooth(t, 4.5, 5.0))
        p.update(look=(7 * watch, lerp(-5, 3, smooth(t, 1.2, 2.0)) * watch), tilt=5 * watch, arm_r=REST + 6 - 16 * smooth(t, 1.2, 2.0) * (1 - go))
        joy = smooth(t, 2.4, 2.6) * (1 - smooth(t, 3.6, 3.8))
        if joy > 0:
            p.update(shut=joy, eyes="smile", mouth="open", open=joy)
    return p


def asleep(t):
    """Asleep where he sits, his head on one side. Now and then it sinks and he rights it."""
    sink = smoother(t, 0.6, 2.2) * (1 - smoother(t, 2.3, 2.9))
    return dict(sit=1.0, arm_r=REST + 52, arm_l=-4.0, shut=1.0, tilt=-6 - 4 * sink, nod=8 + 10 * sink, flare=-10)


def dance(t):
    """The clip shown during every built-in dance move: the cape flung wide on the beat and
    drawn in again, with a laugh."""
    w = 2 * math.pi * t
    out = 0.5 + 0.5 * math.cos(2 * w)
    s = math.sin(w)
    up_l, up_r = max(0.0, s) ** 2, max(0.0, -s) ** 2
    return dict(arm_r=lerp(REST + 12, -14, out), arm_l=lerp(8, 78, out), hand_l=-12 * out, flare=30 * out, lift=10 * out,
                tilt=5 * s, shut=1.0, eyes="smile", mouth="open", open=0.75 + 0.25 * out, brows=(3.0, 0.0),
                leg_l=(0, -10 * up_l, 3 * up_l), leg_r=(0, -10 * up_r, -3 * up_r))


POOF = ((0.0, -640.0, 2.5, 0), (-80.0, -320.0, 2.6, 1), (90.0, -250.0, 2.3, 0))     # where the smoke bursts: x, y from his feet, size, which


def smoke(at, t):
    """A burst of smoke at time `at`, big enough to hide him: three puffs that swell fast, hang,
    and thin away. They swell from small rather than appear, so the burst is quick but not a jump."""
    out = []
    for k, (dx, dy, size, which) in enumerate(POOF):
        age = t - at - 0.03 * k
        if 0.0 <= age < 0.7:
            out.append((CENTRE + dx, FLOOR + dy - 30 * age, size * (0.3 + 0.7 * smooth(age, 0.0, 0.13) + 0.25 * age),
                        smooth(age, 0.0, 0.07) * (1.0 - smooth(age, 0.36, 0.7)), which))
    return tuple(out)


def bat_swarm(t):
    """Bat Swarm, eight beats: he lifts his cape, vanishes in a puff of smoke, and a swarm of
    bats circles where he stood; they gather, another puff, and he is back, cape wide."""
    p = dict(arm_r=REST)
    bats = []
    if t < 0.75:
        u = smoother(t, 0.0, 0.5)
        p.update(arm_r=lerp(REST, -18, u), arm_l=80 * u, hand_l=-12 * u, flare=30 * u, lift=14 * u, shut=0.35 * u, brows=(0, 6 * u),
                 gone=smooth(t, 0.56, 0.68))
    elif t < 3.28:
        p["gone"] = 1.0
    else:
        back = 1 - smoother(t, 3.5, 4.0)
        happy = 1 - smooth(t, 3.7, 3.85)
        p.update(arm_r=lerp(REST, -18, back), arm_l=80 * back, hand_l=-12 * back, flare=30 * back, lift=14 * back,
                 gone=1.0 - smooth(t, 3.28, 3.4))
        if happy > 0:
            p.update(shut=happy, eyes="smile", mouth="open", open=happy)
    if 0.58 <= t < 3.42:
        u = (t - 0.6) / 2.85
        gather = smoother(t, 2.8, 3.3)
        spread = smoother(t, 0.6, 1.05)
        seen = smooth(t, 0.58, 0.72) * (1.0 - smooth(t, 3.28, 3.42))
        for i in range(8):
            turn = 1 if i % 2 else -1
            phi = 2 * math.pi * (i / 8 + 1.1 * u * turn)
            rx = (230 + 130 * rnd(i)) * spread * (1 - gather)
            ry = (130 + 60 * rnd(i, 1)) * spread * (1 - gather)
            x = CENTRE + rx * math.cos(phi)
            y = FLOOR - 470 + ry * math.sin(phi) - 100 * rnd(i, 2) * spread * (1 - gather)
            bats.append((x, y, 0.8 + 0.3 * rnd(i, 3), flapping(t + i * 0.05, 0.18), -15 * math.sin(phi) * turn, "pet", seen,
                         math.sin(phi) >= -0.2))
    p["bats"] = tuple(bats)
    p["puffs"] = smoke(0.5, t) + smoke(3.2, t)
    return p


# ---- Night Flight: off into the night as a bat, under the moon
FLIGHT = [(CENTRE, FLOOR - 470), (CENTRE - 300, FLOOR - 720), (CENTRE - 180, FLOOR - 1040), (CENTRE + 230, FLOOR - 1090),
          (CENTRE + 420, FLOOR - 800), (CENTRE + 150, FLOOR - 620), (CENTRE - 330, FLOOR - 850), (CENTRE - 100, FLOOR - 1130),
          (CENTRE + 270, FLOOR - 940), (CENTRE + 100, FLOOR - 680), (CENTRE, FLOOR - 470)]
FLIGHT_PATH = spline(FLIGHT, closed=False, n=24)


def flight(u):
    """Where the bat is along its flight (u from 0 to 1), and how far it leans into its turn."""
    i = min(len(FLIGHT_PATH) - 1.001, max(0.0, u * (len(FLIGHT_PATH) - 1)))
    k = int(i)
    f = i - k
    (x0, y0), (x1, y1) = FLIGHT_PATH[k], FLIGHT_PATH[k + 1]
    a, b = FLIGHT_PATH[max(0, k - 3)], FLIGHT_PATH[min(len(FLIGHT_PATH) - 1, k + 4)]
    lean = 22.0 * (b[0] - a[0]) / max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-6)
    return lerp(x0, x1, f), lerp(y0, y1, f), lean


def night_flight(t):
    """Night Flight, ten seconds: he spreads his cape and turns into a bat in a puff of smoke,
    flies loops under a crescent moon with his little bat close behind, swoops back down, and
    lands as himself with a bow."""
    p = dict(arm_r=REST)
    bats, stars = [], []
    sky = smoother(t, 0.9, 1.6) * (1 - smoother(t, 7.5, 8.2))
    if sky > 0:
        p["moon"] = (CENTRE - 350, FLOOR - 1060, sky)
    if t < 0.9:
        u = smoother(t, 0.0, 0.6)
        p.update(arm_r=lerp(REST, -18, u), arm_l=80 * u, hand_l=-12 * u, flare=30 * u, lift=14 * u, shut=u, brows=(0, 4 * u),
                 gone=smooth(t, 0.68, 0.8))
    elif t < 8.04:
        p["gone"] = 1.0
    else:
        bow = bump(t, 8.5, 0.4, 0.5, 0.5)
        settle_ = smoother(t, 8.2, 8.75)
        p.update(arm_r=lerp(-18, REST, settle_), arm_l=lerp(80, 0, settle_) + 22 * bow, hand_l=-12 * (1 - settle_),
                 flare=30 * (1 - settle_), lean=11 * bow, nod=14 * bow, tilt=-3 * bow, shut=smooth(bow, 0.3, 0.8),
                 gone=1.0 - smooth(t, 8.04, 8.16))
        if t < 9.6:
            u = smoother(t, 8.2, 9.6)
            bats.append(pet(lerp(CENTRE - 200, CENTRE + 380, u), lerp(FLOOR - 820, FLOOR - 980, u) - 100 * math.sin(math.pi * u), t,
                            banked=10.0, alpha=smooth(t, 8.2, 8.35) * (1 - smooth(t, 9.3, 9.6))))
    if 0.7 <= t < 8.14:
        seen = smooth(t, 0.7, 0.84) * (1.0 - smooth(t, 8.02, 8.14))
        u = smoother(ramp(t, 0.8, 8.05), 0.0, 1.0)
        x, y, lean = flight(u)
        bats.append((x, y, 2.0, flapping(t, 0.3), lean, "count", seen, True))
        for k in range(1, 6):                                   # a trail of little stars
            sx, sy, _ = flight(max(0.0, u - k * 0.011))
            stars.append((sx, sy + 12, 0.55 - 0.08 * k, (0.8 - 0.14 * k) * seen, 20 * k, "twinkle", False))
        lx, ly, ll = flight(max(0.0, u - 0.045))               # his little bat, a moment behind
        bats.append((lx - 2.2 * ll, ly + 52, 0.72, flapping(t, 0.18), ll, "pet", seen, True))
    p["bats"], p["stars"] = tuple(bats), tuple(stars)
    p["puffs"] = smoke(0.62, t) + smoke(7.96, t)
    return p


def carried(t, period=0.8):
    """Picked up: dangling, legs swinging, cape swaying, and not amused."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(arm_r=REST - 6 + 3 * c, arm_l=30 + 5 * s, lean=2.6 * s, tilt=-2 * s, shut=0.42, brows=(-3.0, 9.0), mouth="frown",
                leg_l=(0, 0, 9 * s + 3), leg_r=(0, 0, 9 * c - 3), sway=12 * s, ripple=4.0, ripple_at=t / period)


def falling(t, period=0.4):
    """Dropping through the air: arms up, eyes wide, the cape blown up round him."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(arm_r=-26 + 4 * s, hand_r=8 * c, arm_l=104 + 5 * c, hand_l=8 * s, lift=64 + 8 * s, flare=34 + 5 * c, wide=1.0,
                brows=(7.0, -4.0), mouth="o", leg_l=(0, 0, 13 + 4 * s), leg_r=(0, 0, -13 - 4 * c), tilt=2 * s,
                ripple=9.0, ripple_at=t / period)


# ---- Fishing: the app draws the rod, the line, the float, the pond and the catch. He holds the
# rod in his right glove, at the clip's "grip" in character.json, and his palm stays there in
# every frame: the rod is drawn from that point.
PALM = (760.0, 550.0)                     # the middle of his right palm, in the picture, where he holds the rod
HOLD_GRIP = (769.0, 625.0)                # where his palm is while he waits for a bite: his arm held out, a little lower than at rest
REEL_GRIP = (737.5, 559.0)                # and while he reels in: leaning back, his arm raised, so higher and nearer him
HEEL_L = 401.0                            # the outer end of his left sole, which he leans back on


def palm(pose):
    """Where the middle of his right palm is in a pose, in picture units."""
    p = {**BASE, **pose}
    B = body_matrix(p) @ matrix(move=(0.0, p["sit"] * SIT_DROP))
    return art.apply(B @ matrix(rotate=p["arm_r"], about=SHOULDER_R) @ matrix(rotate=p["hand_r"], about=WRIST_R), PALM)


def reach(pose, grip):
    """The turn of his right arm that puts his palm on `grip`, with the rest of the pose as it
    is (he breathes or leans, and his arm turns at the shoulder to keep his hand where it was)."""
    p = {**BASE, **pose}
    for _ in range(5):
        sx, sy = art.apply(body_matrix(p) @ matrix(move=(0.0, p["sit"] * SIT_DROP)), SHOULDER_R)
        hx, hy = palm(p)
        p["arm_r"] += math.degrees(math.atan2(grip[1] - sy, grip[0] - sx) - math.atan2(hy - sy, hx - sx))
    return p["arm_r"]


def fish_hold(t):
    """Fishing, waiting for a bite: he holds the rod out over the pond in his right hand and
    waits, breathing slowly, his eyes on the float; now and then he blinks. Ten frames a second."""
    breath = math.sin(2 * math.pi * t / 4.0)                  # one slow breath a loop, in and out
    p = dict(held=3, arm_r=30.0, squash=-0.006 * breath, nod=-1.2 * breath, tilt=3.0 + 0.5 * breath, face=(3.0, 1.5),
             look=(7.0, 5.0), shut=blink(t, (1.2, 3.3), 0.25), arm_l=2.0 + 1.5 * breath, ripple=2.0, ripple_at=t / 4.0)
    p["arm_r"] = reach(p, HOLD_GRIP)
    return p


def fish_reel(t):
    """Fishing, reeling in a catch: leaning back, his brows knit, his eyes narrowed on the catch
    and his mouth set, he gives the rod a tug twice a turn, screwing up his eyes as he pulls and
    swinging his free arm out to keep his balance. Fifteen frames a second."""
    u = (t % 0.4) / 0.4
    tug = smoother(u, 0.0, 0.35) if u < 0.35 else 1.0 - smoother(u, 0.35, 1.0)   # a quick pull, a slower give
    lean = -4.0 - 1.6 * tug
    heel = (CENTRE - HEEL_L) * math.sin(math.radians(-lean))  # how far leaning back would put his left heel through the floor
    p = dict(held=2, arm_r=12.0, lean=lean, leg_l=(0.0, -heel, 0.0), squash=0.008 * tug, nod=2.0 * tug, tilt=-1.5 - 1.5 * tug,
             face=(2.0, 0.0), look=(5.0, 2.5), shut=0.4 + 0.2 * tug, brows=(-5.0 - 1.0 * tug, 14.0 + 3.0 * tug), mouth="frown",
             arm_l=10.0 + 12.0 * tug, hand_l=-6.0 * tug, flare=6.0 + 4.0 * tug, ripple=3.0, ripple_at=t / 0.8)
    p["arm_r"] = reach(p, REEL_GRIP)
    return p


def prepare(poses, fps, loops):
    """Follow-through: the cape trails behind his movements and settles after them. A clip whose
    poses are `held` for more than a thirtieth of a second then shows each of them for that
    long, follow-through and all, so each picture is saved once (the fishing clips)."""
    lean = art.motion(poses, "lean", fps, loops)
    for p, v in zip(poses, lean):
        p["_lean"] = v
    springs = {
        "sway": (lambda p, i: p.get("sway", 0.0) - 0.45 * p["_lean"], 1.9, 0.42),
        "flare": (lambda p, i: p.get("flare", 0.0), 2.4, 0.5),
    }
    out = art.follow(poses, fps, loops, springs)
    for p in out:
        p.pop("_lean", None)
    return [dict(out[i - i % p["held"]]) if p.get("held", 1) > 1 else p for i, p in enumerate(out)]


CLIPS = {
    # key: name in the Dance move menu, the clip, its length in seconds, pixels (1: full)
    "idle": (None, idle, 8.0, 1.0),
    "walk": (None, walk, 0.6, 1.0),
    "sit": (None, sitting, 6.0, 1.0),
    "sleep": (None, asleep, 4.0, 1.0),
    "dance": ("Cape Swish", dance, 1.0, 1.0),
    "dance_bat_swarm": ("Bat Swarm", bat_swarm, 4.0, 0.7),
    "dance_night_flight": ("Night Flight", night_flight, 10.0, 0.6),
    "drag": (None, carried, 0.8, 1.0),
    "fall": (None, falling, 0.4, 1.0),
    "fish_hold": (None, fish_hold, 4.0, 0.75),
    "fish_reel": (None, fish_reel, 0.8, 0.75),
}
POINTS = {
    # Points of a clip that the app needs, in picture units: "grip" is where his hand holds the
    # fishing rod (character.json gives it in the frames' own pixels, like the anchor).
    "fish_hold": {"grip": HOLD_GRIP},
    "fish_reel": {"grip": REEL_GRIP},
}

STANDING = dict(arm_r=REST)
TARGET_HEIGHT = 158                       # how tall he stands on screen, in pixels at 100%

SHOWCASE = [
    # The picture in the README (docs/dracula.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Waving", "idle", 2.3, None),
    ("Walking", "walk", 0.15, None),
    ("Cape Swish (every dance move)", "dance", 0.0, (200, 50, 70)),
    ("Bat Swarm", "dance_bat_swarm", 1.7, (130, 80, 200)),
    ("Night Flight", "dance_night_flight", 3.0, False),        # he is a bat, up by the moon
    ("Sitting with his bat", "sit", 3.0, None),
    ("Napping", "sleep", 0.0, None),
]


def main():
    args = sys.argv[1:]
    if "--parts" in args:
        CUT.sheet(scale=0.5).save(args[args.index("--parts") + 1])
        return
    if "--outlines" in args:
        CUT.overlay().save(args[args.index("--outlines") + 1])
        return
    if "--showcase" in args:
        art.showcase(PACK.parent.parent / "docs" / "dracula.png", SHOWCASE, CLIPS, render, VIEW, (CENTRE, FLOOR), STANDING,
                     prepare=prepare)
        return
    if "--preview" in args:
        i = args.index("--preview")
        out, key = args[i + 1], args[i + 2]
        moments = [float(a) for a in args[i + 3:] if not a.startswith("--")]
        _, clip, seconds, _ = CLIPS[key]
        moments = moments or [seconds * k / 8 for k in range(8)]
        big = 2.0 if "--big" in args else 1.0
        art.strip(render, clip, seconds, moments, DENSITY * big, prepare=prepare).save(out)
        return
    only = [a for a in args if not a.startswith("--")]
    art.build_pack(PACK, "Dracula", CLIPS, render, VIEW, (CENTRE, FLOOR), DENSITY, STANDING, TARGET_HEIGHT, prepare=prepare,
                   only=only, sheet=HERE / "sheet.png" if "--sheet" in args else None, points=POINTS)


if __name__ == "__main__":
    main()
