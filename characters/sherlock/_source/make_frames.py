#!/usr/bin/env python3
"""Makes Sherlock, the pocket-sized detective, out of his picture, and builds every animation
in his pack.

    python3 make_frames.py                 # writes the sheets and character.json into the pack
    python3 make_frames.py --sheet         # also saves sheet.png, a few frames of every clip
    python3 make_frames.py idle walk       # only rebuilds the clips named
    python3 make_frames.py fish_hold fish_reel                    # only the two fishing clips
    python3 make_frames.py --showcase      # draws docs/sherlock.png, the picture in the README
    python3 make_frames.py --preview out.png idle 1.5 2.0 2.5     # moments of a clip, side by side
    python3 make_frames.py --parts parts.png                      # the picture cut into its parts
    python3 make_frames.py --outlines cut.png                     # the picture with every part's outline on it

Sherlock Holmes is the character of Arthur Conan Doyle's stories, who is in the public domain.
This Sherlock is one picture, reference.jpg (not kept in the repository: to rebuild him, put it
in this folder, and check_picture() says which file it must be): a drawing of him standing with
his magnifying glass and waving, made with an AI image generator and supplied by the project's
author. Every frame of every clip is that drawing, moved: this script lifts him off the paper,
cuts him into parts along the drawn lines (hat, head, eyes, brows, mouth, the glass and the
hand that holds it, sleeves, coat, legs), paints in what each part hid, and poses the parts
like a paper puppet, bending them softly so nothing shows a seam. The tools for all of that are
in tools/paper_puppet.py. His violin, the kitten, the paw prints and the like are not in the
picture; they are painted here in its style.

Each clip is a function of time that returns a pose; layers() turns a pose into the things
to draw. His hat and his coat follow his movements on springs.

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
from paper_puppet import (Chain, Fade, Layer, Lid, Painter, Warp, beyond, both, bump, disc, free, lerp, matrix,  # noqa: E402
                        oval, ramp, smooth, smoother, spline, under_curve)

np = art.np
PICTURE = HERE / "reference.jpg"
# The picture Sherlock is made from. It is not kept in the repository: to rebuild him, put it here
# (the author has it). Every point of the cut below is measured on that one file, so the script
# stops if the file here is another one. (Copying this script to make a buddy of your own: set
# this to None, or to your picture's SHA-256.)
PICTURE_SHA256 = "b612164fcce371b114f8728bba571ea8400db0ae7a8c8f83a3099e8b9bbb864f"


def check_picture():
    """Stops, saying why, if the picture is not here or is not the one Sherlock was made from."""
    if not PICTURE.exists():
        sys.exit(f"{PICTURE} is missing. The picture Sherlock is made from is not kept in the "
                 f"repository: put it here as {PICTURE.name} and run this again (its SHA-256 is "
                 f"{PICTURE_SHA256}).")
    if PICTURE_SHA256 is not None:
        found = hashlib.sha256(PICTURE.read_bytes()).hexdigest()
        if found != PICTURE_SHA256:
            sys.exit(f"{PICTURE} is not the picture Sherlock was made from (its SHA-256 is {found}, "
                     f"not {PICTURE_SHA256}): every point of the cut is measured on that one.")

# ---------------------------------------------------------------- the picture, cut into parts
# Points are in the picture's own pixels; "l" and "r" are our left and right, as in the
# picture. Between two plain points an outline follows the drawn line; a free() point is
# reached by a straight cut. A part's outline goes round the WHOLE part, the bits hidden
# behind the parts in front of it included.
FLOOR = 948.0                             # where his soles are
CENTRE = 512.0                            # the point between his feet
NECK = (508.0, 548.0)
SHOULDER_L = (345.0, 645.0)               # under the coat's flap: the hidden round end of the sleeve that holds the glass
ARM_ROOT = (352.0, 640.0)                 # where that sleeve comes out from under the flap
FLAP_EDGE = [(292, 642), (309, 635), (320, 631), (332, 632), (345, 636), (358, 643), (370, 651), (382, 662), (392, 674), (399, 685),
             (410, 692)]                  # the flap's lower edge, as it lies across the sleeve
GRIP = (388.0, 730.0)                     # the middle of the fist that holds the glass
SHOULDER_R = (650.0, 610.0)               # the middle of the waving arm's armhole
WRIST_R = (724.0, 572.0)
HIP_L, HIP_R = (458.0, 838.0), (577.0, 838.0)
HAT = (500.0, 300.0)                      # the middle of the hat's lower edge
TALL = FLOOR - 46.0                       # how tall he stands, in picture units

LENS = (437.4, 655.4)                     # the middle of the magnifying glass
LENS_GLASS = 33.0                         # the glass itself reaches to here: the inner edge of the rim
LENS_RIM = 47.4                           # the middle of the rim's outer line
RIM_OUTSIDE = 51.5                        # nothing of the rim is further out than this
HANDLE = ((414.0, 694.0), (364.0, 777.0))  # the handle's middle line, from the rim down to its end
SKULL = (497.0, 345.0, 228.0, 207.0)      # under his hat, the top of his head: centre and the two radii

EYES = {
    # For each eye: the middle of the iris and its size, the top of the opening (the lower
    # edge of the upper lash line) and the lower lid, corner to corner.
    "eye_l": dict(iris=(453.7, 416.7), r=30.0,
                  lid=[(415, 420), (417, 411), (420, 402), (424, 395), (430, 389), (437, 384), (444, 381), (451, 379), (457, 378),
                       (464, 379), (471, 381), (478, 384), (485, 389), (492, 394), (496, 402), (498, 411)],
                  low=[(415, 420), (417, 430), (423, 439), (432, 446), (442, 449), (451, 450), (460, 450), (469, 449), (478, 447),
                       (486, 443), (492, 434), (496, 422), (498, 411)]),
    "eye_r": dict(iris=(613.0, 409.7), r=25.5,
                  lid=[(590, 410), (591, 400), (594, 391), (597, 385), (602, 379), (608, 375), (613, 373), (619, 372), (624, 372),
                       (630, 374), (635, 376), (641, 381), (646, 388), (650, 395), (652, 402), (653, 410)],
                  low=[(590, 410), (591, 419), (594, 427), (598, 433), (605, 438), (611, 440), (618, 440), (625, 438), (632, 438),
                       (638, 437), (645, 433), (650, 425), (652, 417), (653, 410)]),
}
BROW_L, BROW_R = (448.0, 338.0), (628.0, 332.0)          # the middle of each brow
MOUTH = (538.0, 472.0)
FEATURES = ("brow_l", "brow_r", "eye_l", "eye_r", "mouth")


def ring(centre, radius, n=24):
    """Points round a circle."""
    cx, cy = centre
    return [(cx + radius * math.cos(2 * math.pi * i / n), cy + radius * math.sin(2 * math.pi * i / n)) for i in range(n)]


def skull(a0=8.0, a1=172.0, n=15):
    """The top of his head, from above one ear over to above the other, as points."""
    cx, cy, rx, ry = SKULL
    return [(cx + rx * math.cos(math.radians(lerp(a0, a1, i / (n - 1)))), cy - ry * math.sin(math.radians(lerp(a0, a1, i / (n - 1)))))
            for i in range(n)]


def along_handle(t, s):
    """A point of the handle: `t` pixels down it from the rim, `s` pixels to the side."""
    a, b = np.array(HANDLE[0]), np.array(HANDLE[1])
    d = (b - a) / np.linalg.norm(b - a)
    p = a + d * t + np.array([d[1], -d[0]]) * s
    return float(p[0]), float(p[1])


# Lines drawn on the painted-in bits: the outline a part would have had where it was hidden.
INK = {
    "hat_back": [[(264, 426), (274, 428), (286, 429), (298, 427), (311, 418), (319, 397), (314, 362), (301, 340)]],
    "arm_l": [[(398, 680), (385, 650), (365, 625), (340, 610), (315, 612), (300, 625), (294, 640)]],
    "coat": [
        [(385, 541), (420, 529), (470, 523), (500, 521), (540, 523), (580, 528), (604, 539)],     # the top of the collar, under his chin
        [(357, 757), (347, 730), (338, 695), (328, 662), (316, 642)],                             # its side, under the sleeve that holds the glass
        [(650, 569), (662, 569), (671, 573), (679, 582), (684, 597), (684, 612), (680, 630), (672, 644), (661, 654), (649, 659),
         (640, 658)],                                                                             # a round shoulder, under the waving arm
    ],
    "leg_l": [[(409, 840), (407, 815), (420, 798), (460, 794), (498, 798), (508, 815), (505, 840)]],
    "leg_r": [[(531, 840), (529, 815), (540, 798), (580, 795), (618, 798), (628, 815), (624, 840)]],
}
# The same, for lines that are straight from point to point.
INK_STRAIGHT = {
    "glass": [[along_handle(10, -9.5), along_handle(82, -8.0)], [along_handle(10, 8.5), along_handle(82, 13.0)]],   # the handle, behind his fist
    "coat": [
        [(447, 606), (432, 618), (458, 630), (484, 641)],         # the point of the lapel, behind the glass and a sparkle
        [(438, 717), (388, 760), (399, 772), (424, 750)],         # the pocket's flap, behind his fist
    ],
}


def cut_picture():
    """The figure of the picture, and the Cut that splits it into parts (the one in front first)."""
    fig = art.lift(PICTURE, inside=(500, 700), shadow_top=868)
    cut = art.Cut(fig)
    handle = cut.area([along_handle(-2, -12.0), along_handle(-2, 11.0), along_handle(98.5, 16.5), along_handle(98.5, -12.0)])
    # -- the two sparkles on the magnifying glass (cut close: what is behind them is painted in)
    cut.part("glint_a", [free(397, 589), free(402.5, 605), free(415, 611.5), free(405.5, 618.5), free(403.5, 636), free(396, 621),
                         free(380, 614.5), free(392, 606.5)], soft=1.2, halo=4)
    cut.part("glint_b", [free(478.5, 608), free(483, 618), free(490, 622.5), free(487, 627), free(493, 638), free(488, 646),
                         free(481, 636), free(476, 630), free(467, 623), free(474, 617)], soft=1.2, halo=4)
    # -- the face: each feature with a soft edge in the skin round it
    cut.part("brow_l", [free(413, 356), free(416, 345), free(424, 336), free(433, 328), free(443, 322), free(454, 319), free(464, 319),
                        free(474, 322), free(480, 329), free(482, 340), free(478, 346), free(466, 349), free(454, 350), free(444, 352),
                        free(434, 356), free(425, 360), free(417, 359)], soft=1.6)
    cut.part("brow_r", [free(593, 326), free(596, 318), free(604, 315), free(614, 314), free(624, 316), free(634, 320), free(641, 324),
                        free(650, 332), free(657, 341), free(663, 348), free(661, 352), free(652, 351), free(642, 348), free(630, 344),
                        free(618, 342), free(606, 342), free(598, 340), free(594, 334)], soft=1.6)
    cut.part("eye_l", [free(400, 436), free(401, 418), free(403, 402), free(409, 388), free(420, 376), free(434, 367), free(450, 362),
                       free(460, 354), free(476, 354), free(492, 362), free(500, 374), free(505, 390), free(506, 410), free(505, 428),
                       free(500, 442), free(488, 451), free(472, 456), free(454, 457), free(438, 456), free(424, 452), free(410, 446)],
             soft=1.6)
    cut.part("eye_r", [free(582, 406), free(583, 392), free(587, 378), free(590, 364), free(594, 354), free(602, 347), free(614, 345),
                       free(626, 348), free(638, 354), free(650, 361), free(661, 371), free(669, 384), free(674, 400), free(674, 416),
                       free(670, 428), free(660, 436), free(648, 441), free(636, 446), free(620, 447), free(604, 445), free(593, 437),
                       free(585, 424)], soft=1.6)
    cut.part("mouth", [free(498, 464), free(503, 455), free(514, 453), free(524, 461), free(540, 468), free(556, 466), free(566, 460),
                       free(576, 463), free(578, 474), free(570, 484), free(556, 489), free(538, 491), free(522, 487), free(508, 479)],
             soft=1.6)
    # -- the deerstalker: its crown, peak and bow sit in front of his hair
    cut.part("hat", [(255, 342), (265, 344), (280, 337), (300, 325), (320, 314), (340, 305), (355, 298), (365, 298), (380, 299),
                     (400, 301), (420, 303), (440, 303), (460, 302), (480, 300), (500, 296), (520, 293), (540, 290), (560, 287),
                     (580, 285), (600, 283), (620, 283), (640, 284), (660, 287), (680, 291), (700, 297), (720, 305), (735, 312),
                     (746, 318), free(775, 320), free(790, 250), free(700, 60), free(450, 20), free(250, 80), free(215, 300),
                     free(238, 338)])
    # -- the head: face, ears and hair, and under the hat the top of the skull
    cut.part("head", [free(272, 350), (270, 362), (269, 372), (258, 381), (247, 388), (260, 391), (272, 393), (269, 402), (273, 412),
                      (279, 423), free(262, 440), free(262, 480), free(300, 512), free(325, 530), free(362, 540), free(378, 528),
                      free(392, 524), (402, 525), (410, 528), (420, 533), (430, 537), (440, 541), (460, 548), (480, 552), (500, 555),
                      (520, 556), (540, 554), (560, 551), (580, 546), (600, 540), (620, 531), free(650, 530), free(690, 492),
                      free(712, 470), free(760, 468), free(790, 380), free(778, 322), free(760, 314)] + [free(x, y) for x, y in skull()])
    # -- the rear flap of the hat, behind his head
    cut.part("hat_back", [free(238, 338), free(262, 340), free(300, 336), free(314, 360), free(320, 395), free(312, 420), free(296, 430),
                          free(268, 429), free(250, 440), free(202, 425), free(198, 392), free(222, 350)])
    # -- the waving arm. It is cut softly just outside the armhole's seam, which stays on the
    #    coat with its stitches; the sleeve keeps its own top and bottom outlines.
    cut.part("arm_r", [free(668, 572), free(669, 566), free(662, 556), free(664, 540), free(680, 528), free(686, 495), free(720, 470),
                       free(790, 480), free(800, 560), free(770, 640), free(700, 675), free(660, 672), free(640, 670), free(638, 661),
                       free(641, 655), free(645, 648), free(650, 638), free(654, 626), free(657, 614), free(659, 602), free(661, 590),
                       free(664, 580)],
             soft_at=[((666, 561), (668, 572), 2.0), ((668, 572), (664, 580), 2.5), ((664, 580), (659, 602), 3.0),
                      ((659, 602), (654, 626), 3.0), ((654, 626), (648, 642), 3.0), ((648, 642), (641, 655), 2.5),
                      ((641, 655), (639, 665), 2.0)])
    # -- the hand that holds the glass: found by its brightness, inside a loose outline
    fist = cut.blob([(385, 722), (378, 745)], light_above=150.0, reach=7) & cut.area([
        (368, 700), (392, 693), (403, 698), (420, 716), (422, 742), (412, 756), (394, 765), (376, 762), (364, 752), (360, 735), (362, 715)])
    cut.part("hand_l", [free(384, 722), free(392, 728), free(383, 732)], also=fist)
    # -- the rim of the glass with its handle, and behind the rim the glass itself
    cut.part("glass", ring(LENS, LENS_RIM, 28), also=handle, avoid=cut.area(ring(LENS, LENS_GLASS, 64)))
    cut.part("lens", [free(x, y) for x, y in ring(LENS, LENS_GLASS + 1.5, 48)])
    # -- the flap of the coat over his shoulder: the sleeve comes out from under it
    cut.part("lapel_l", [free(296, 640), free(300, 610), free(340, 570), free(372, 545), free(382, 536), free(400, 530), free(405, 600),
                         free(405, 684), free(399, 685), (392, 674), (382, 662), (370, 651), (358, 643), (345, 636), (332, 632),
                         (320, 631), (309, 635)], soft_at=[((401, 545), (405, 600), 2.0), ((405, 600), (405, 672), 2.0)])
    # -- that sleeve, with its strap and shirt cuff, and a round shoulder hidden under the flap
    cut.part("arm_l", [free(292, 640), free(288, 690), free(300, 730), free(330, 762), free(352, 760), free(366, 744), free(372, 722),
                       free(392, 703), free(400, 692), free(398, 680), free(385, 650), free(365, 625), free(340, 610), free(315, 612),
                       free(300, 625)])
    # -- the coat, shirt and tie: in front of the legs, behind everything else. The outline is
    #    the WHOLE coat: the collar under his chin, a round shoulder under the waving arm, and
    #    its side under the sleeve that holds the glass.
    cut.part("coat", [free(384, 524), free(420, 522), free(470, 520), free(500, 519), free(540, 520), free(580, 522), free(606, 528),
                      free(634, 534), free(645, 552), free(660, 556), free(668, 564), free(678, 574), free(684, 588), free(686, 604),
                      free(684, 622), free(677, 640), free(666, 654), free(650, 664), free(640, 668), free(690, 760), free(700, 830),
                      free(656, 813), (640, 822), (620, 829), (600, 834), (580, 837), (560, 838), (540, 839), (520, 838), (500, 836),
                      (480, 835), (460, 834), (440, 832), (420, 831), (400, 827), (385, 821), (370, 815), (360, 811), (354, 805),
                      (353, 795), free(346, 780), free(350, 768), free(352, 760), free(346, 730), free(338, 695), free(328, 662),
                      free(316, 642), free(300, 642), free(296, 610), free(340, 566), free(374, 536)])
    # -- the legs: trousers and boots, their tops rounded off under the coat
    cut.part("leg_l", [free(418, 795), free(500, 795), free(516, 800), free(516, 955), free(380, 955), free(380, 880), free(400, 845),
                       free(404, 800)])
    cut.part("leg_r", [free(516, 800), free(534, 795), free(622, 795), free(632, 800), free(640, 845), free(665, 880), free(665, 955),
                       free(516, 955)])
    before = {name: cut.seen[name].copy() for name in cut.names}
    cut.settle()
    # settle() gives a part the dark pixels beside the lines its outline follows. Round the
    # rim, that takes in the ends of other lines that run up to it (the flap's edge, the
    # sleeve's): those go back, so the rim stays a clean ring.
    extra = cut.seen["glass"] & ~(cut.area(ring(LENS, RIM_OUTSIDE, 64)) | handle) & ~before["glass"]
    cut.seen["glass"] &= ~extra
    for name in cut.names:
        if name != "glass":
            cut.seen[name] |= extra & before[name]
    # The end of the handle, below his fist, is cut off from the rest of the glass: it stays.
    end = cut.area([along_handle(66, -14), along_handle(66, 18), along_handle(100, 18), along_handle(100, -14)])
    cut.tidy(keep=end)
    cut.tidy(keep=end)                    # (a speck handed on by a later part is tidied in turn)
    cut.sweep()
    cut.together("hat", "hat_back")
    cut.together("coat", "lapel_l")
    cut.together("glass", "lens", "hand_l", "glint_a", "glint_b")
    return fig, cut


def paint_skull(cut, sprite):
    """Paints the top of his head, which the hat hides, as hair. Left to itself the kit paints
    a hidden bit from whatever of the part is nearest, and here that is partly his forehead;
    so the top of the head is painted from his hair alone, shaded like it, and given its outline."""
    fig = cut.figure
    r, b = fig.rgb[..., 0], fig.rgb[..., 2]
    hair = cut.seen["head"] & (fig.lum > 36) & (fig.lum < 110) & (r - b > 15)
    under = (cut.shape["head"] & cut.seen["hat"]) | (cut.seen["head"] & art.grow(cut.seen["hat"], 2))
    source = hair & art.grow(cut.seen["hat"], 30)
    near, (x0, y0, x1, y1) = cut.repaint(sprite, under, source, blur=3.0, grain=0.0)
    box = (slice(y0, y1), slice(x0, x1))
    want, src, rgb = under[box], source[box], fig.rgb[box]
    # Near his real hair the paint takes that hair's colours, so the two meet without a seam;
    # further up it is one even brown, which keeps the light and shade of his fringe from
    # being smeared up over the whole head.
    usual = np.median(rgb[src], axis=0)
    far = np.clip(1.0 - art.gauss(src.astype(np.float32), 9.0) * 4.0, 0, 1)[..., None]
    paint = near + (usual - near) * far * far * (3 - 2 * far)
    # Lit from above and a little from the left, and darker towards the edge of the skull.
    cx, cy, rx, ry = SKULL
    yy, xx = np.mgrid[y0:y1, x0:x1]
    u, v = (xx - cx) / rx, (yy - cy) / ry
    rim = np.clip((np.hypot(u, v) - 0.72) / 0.28, 0, 1)
    lit = np.clip(1.0 - np.hypot(u + 0.25, v + 0.55) / 0.75, 0, 1)
    paint = paint * (1 - 0.22 * rim[..., None] ** 2) * (1 + 0.16 * (lit * lit * (3 - 2 * lit))[..., None])
    paint = paint + art.grain_for(rgb, src, want)
    line = art.gauss(art.stroke_mask(want.shape, [(x - x0, y - y0) for x, y in spline(skull(), n=8)], 7.0), 0.6)
    line = line * np.clip(art.gauss(art.grow(want, 3).astype(np.float32), 1.0) * 1.3, 0, 1)
    paint = paint + (cut.ink_colour - paint) * line[..., None]
    cut.put(sprite, paint, np.maximum(want.astype(np.float32), line), (x0, y0))


def paint_skin(cut, sprite):
    """Paints his face under his eyes, brows and mouth as skin alone: a blink or another mouth
    needs clean skin there, not a smudge of the hair or the lines beside it."""
    fig = cut.figure
    r, b = fig.rgb[..., 0], fig.rgb[..., 2]
    under = np.zeros((fig.h, fig.w), bool)
    for name in FEATURES:
        under |= cut.shape["head"] & cut.seen[name]
    cut.repaint(sprite, under, cut.seen["head"] & (fig.lum > 140) & (r > 180) & (r - b > 25))


def mend_rim(cut, sprite):
    """Paints the bits of the rim that the two sparkles hide. A rim is the same all the way
    round, so each hidden bit is copied from the rim somewhere else: turned half way round
    for the sparkle on the left, a quarter turn for the one on the right."""
    fig = cut.figure
    cx, cy = LENS
    yy, xx = np.mgrid[0:fig.h, 0:fig.w]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    r = np.hypot(dx, dy)
    rim = (r >= LENS_GLASS - 1.0) & (r <= RIM_OUTSIDE)
    before = art.Sprite(sprite.rgba.copy(), sprite.x0, sprite.y0)
    for name, turn in (("glint_a", 180.0), ("glint_b", 90.0)):
        ys, xs = np.nonzero(rim & art.grow(cut.seen[name], 1))
        c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        px, py = dx[ys, xs], dy[ys, xs]
        got = before.sample(np.stack([cx + px * c - py * s_, cy + px * s_ + py * c], 1).astype(np.float32))
        u, v = xs - int(round(sprite.x0)), ys - int(round(sprite.y0))
        ok = (u >= 0) & (v >= 0) & (u < sprite.w) & (v < sprite.h)
        sprite.rgba[v[ok], u[ok]] = got[ok]
    sprite._levels = {}


check_picture()
FIG, CUT = cut_picture()
S = {name: CUT.sprite(name, ink=[spline(line, n=8) for line in INK.get(name, [])] + [list(line) for line in INK_STRAIGHT.get(name, [])])
     for name in CUT.names}
paint_skull(CUT, S["head"])
paint_skin(CUT, S["head"])
mend_rim(CUT, S["glass"])
GRAIN = art.grain_tile(FIG, (520, 740, 584, 804))          # a plain patch of his coat
LINE = tuple(float(v) for v in CUT.ink_colour)


# ---------------------------------------------------------------- things painted in the picture's style
def paint(box):
    return Painter(box, ink=LINE, grain=GRAIN)


def paint_mouths():
    """Mouths the picture does not have: open in a grin, a small "o", and teeth gritted."""
    out = {}
    inside, tongue, tooth = (150, 52, 52), (242, 138, 132), (255, 252, 246)
    p = paint((480, 440, 600, 520))
    pts = spline([(510, 462), (526, 467), (552, 467), (568, 460), (566, 480), (552, 494), (538, 497), (522, 492), (512, 478)],
                 closed=True, n=6)
    m = p.shape(pts, inside, line=5.0, shade=0.22, glow=0)
    p.shape(oval(540, 495, 18, 9), tongue, line=0, shade=0.1, glow=0.1, within=m)
    p.shape([(516, 462), (562, 462), (560, 471), (518, 471)], tooth, line=0, shade=0, glow=0, within=m)
    out["open"] = p.sprite()
    p = paint((505, 445, 575, 510))
    m = p.shape(oval(539, 476, 11, 13), inside, line=4.6, shade=0.2, glow=0)
    p.shape(oval(539, 484, 7, 5), tongue, line=0, shade=0, glow=0.1, within=m)
    out["o"] = p.sprite()
    p = paint((488, 440, 592, 506))
    pts = spline([(511, 464), (538, 461), (565, 464), (570, 472), (565, 481), (538, 484), (511, 481), (506, 472)], closed=True, n=6)
    m = p.shape(pts, tooth, line=4.6, shade=0.14, glow=0)
    p.stroke([(509, 472.5), (567, 472.5)], 2.6, within=m)                 # where the teeth meet
    for x in (523.0, 538.0, 553.0):
        p.stroke([(x, 462), (x, 483)], 2.0, within=m)
    out["grit"] = p.sprite()
    return out


def paint_violin():
    """A violin, lying along the x axis: its chin end at (0, 0), its scroll at about (250, 0)."""
    p = paint((-20, -70, 280, 70))
    wood, dark, light = (206, 112, 48), (92, 52, 34), (238, 170, 96)
    p.shape([(120, -9), (236, -7), (236, 7), (120, 9)], dark, line=5.0, shade=0.2)
    p.shape(oval(246, 0, 15, 13), dark, line=5.0, shade=0.25)
    p.stroke(spline([(240, -4), (250, -5), (253, 2), (246, 5)], n=6), 2.6, colour=(60, 34, 24))
    for x, y in ((222, -13), (234, 13), (212, 13), (226, -13)):
        p.shape(oval(x, y, 4.2, 4.2), (60, 34, 24), line=0, shade=0, glow=0)
    body = spline([(0, 0), (6, -30), (30, -48), (58, -44), (72, -30), (86, -34), (108, -42), (128, -30), (134, 0),
                   (128, 30), (108, 42), (86, 34), (72, 30), (58, 44), (30, 48), (6, 30)], closed=True, n=8)
    m = p.shape(body, wood, line=6.0, shade=0.32, glow=0.22)
    p.soft(oval(40, -14, 24, 14), light, blur=5, alpha=0.45, within=m)
    p.shape([(70, -7), (150, -6), (150, 6), (70, 7)], (52, 34, 30), line=0, shade=0, glow=0)
    p.shape([(4, -8), (36, -5), (36, 5), (4, 8)], (52, 34, 30), line=0, shade=0, glow=0)
    p.stroke([(52, -13), (52, 13)], 3.6, colour=(238, 214, 170))
    for y in (-4.5, -1.5, 1.5, 4.5):
        p.stroke([(34, y), (238, y * 0.8)], 1.1, colour=(240, 232, 214), alpha=0.9)
    for side in (-1, 1):
        p.stroke(spline([(44, side * 22), (50, side * 27), (58, side * 22), (64, side * 27)], n=6), 2.4, colour=(70, 36, 24))
    return p.sprite()


def paint_bow():
    """A violin bow along the x axis: the hand holds it at (0, 0), its tip is at (330, 0)."""
    p = paint((-40, -22, 350, 22))
    p.shape([(-30, -5), (330, -3), (338, 2), (330, 3), (-30, 4)], (124, 70, 40), line=4.2, shade=0.2)
    p.shape([(-26, 3), (4, 3), (4, 14), (-26, 14)], (52, 34, 30), line=3.6, shade=0.1)
    p.stroke([(4, 11), (328, 6)], 3.2, colour=(246, 240, 226))
    p.shape([(322, 2), (336, 2), (332, 10), (324, 10)], (236, 226, 204), line=2.4, shade=0, glow=0)
    return p.sprite()


def paint_note(double=False):
    """A music note (or two joined by a beam), cream with the picture's line round it."""
    p = paint((-50, -70, 70, 40))
    cream = (255, 246, 214)
    heads = [(0, 0)] if not double else [(-18, 6), (28, -6)]
    for hx, hy in heads:
        p.shape([(hx + 9, hy - 2), (hx + 15, hy - 2), (hx + 15, hy - 52), (hx + 9, hy - 52)], cream, line=4.4, shade=0, glow=0)
    if double:
        p.shape([(-9, -48), (43, -60), (43, -46), (-9, -34)], cream, line=4.4, shade=0, glow=0)
    else:
        p.shape(spline([(12, -52), (30, -40), (30, -22), (22, -30), (12, -38)], closed=True, n=5), cream, line=4.4, shade=0, glow=0)
    for hx, hy in heads:
        p.shape(oval(hx, hy, 14, 10.5, -20), cream, line=4.4, shade=0.12, glow=0)
    return p.sprite()


def paint_mark(kind):
    """A "?" or a "!", for over his head. Its dot is at (0, 0)."""
    p = paint((-50, -110, 50, 30))
    cream = (255, 246, 214)
    if kind == "!":
        p.shape([(-12, -100), (12, -100), (7, -26), (-7, -26)], cream, line=5.0, shade=0.12, glow=0)
    else:
        hook = spline([(-22, -74), (-14, -96), (8, -102), (26, -86), (22, -62), (4, -48), (0, -28)], n=10)
        p.stroke(hook, 26.0)
        p.stroke(hook, 16.0, colour=cream)
    p.shape(oval(0, 0, 11, 11), cream, line=5.0, shade=0.12, glow=0)
    return p.sprite()


def paint_sparkle():
    """A four-pointed star like the two that glint on his magnifying glass."""
    p = paint((-36, -44, 36, 44))
    pts = []
    for i in range(8):
        r = (38 if i % 4 == 0 else 26) if i % 2 == 0 else 7.0
        a = math.radians(i * 45 - 90)
        pts.append((r * math.cos(a), r * math.sin(a)))
    p.shape(pts, (255, 238, 140), line=2.2, shade=0, glow=0)
    p.soft(oval(0, 0, 9, 12), (255, 255, 236), blur=2, alpha=0.9)
    return p.sprite(grain=0.5)


def paint_paw():
    """A paw print on the floor."""
    p = paint((-30, -26, 30, 22))
    brown = (96, 62, 48)
    p.shape(oval(0, 6, 15, 10), brown, line=0, shade=0, glow=0, alpha=0.85)
    for x, y in ((-17, -8), (-6, -15), (7, -15), (18, -8)):
        p.shape(oval(x, y, 5.6, 6.0), brown, line=0, shade=0, glow=0, alpha=0.85)
    return p.sprite(grain=0.6)


def paint_kitten():
    """A ginger kitten, sitting, looking at us: its body and head, and its tail by itself so
    that it can swish. Its feet are at (0, 0); it is about 190 units tall."""
    fur, dark, cream, pink = (236, 150, 66), (198, 104, 40), (255, 240, 214), (244, 150, 150)
    t = paint((-10, -90, 110, 20))
    tail = spline([(8, 0), (40, 4), (70, -14), (82, -44), (74, -66)], n=8)
    t.stroke(tail, 30.0)
    t.stroke(tail, 20.0, colour=fur)
    t.stroke(tail[-6:], 20.0, colour=cream)
    k = paint((-80, -200, 80, 12))
    body = spline([(-46, 0), (-52, -40), (-36, -78), (0, -90), (36, -78), (52, -40), (46, 0), (0, 4)], closed=True, n=8)
    m = k.shape(body, fur, line=6.0, shade=0.28, glow=0.16)
    k.shape(spline([(-20, -4), (-24, -44), (0, -64), (24, -44), (20, -4)], closed=True, n=6), cream, line=0, shade=0.1, glow=0, within=m)
    for side in (-1, 1):
        k.shape(oval(side * 22, -4, 14, 10), cream, line=4.6, shade=0.1, glow=0)
    for side in (-1, 1):
        e = k.shape([(side * 22, -150), (side * 50, -186), (side * 56, -136)], fur, line=6.0, shade=0.2, glow=0)
        k.shape([(side * 31, -150), (side * 47, -172), (side * 51, -142)], pink, line=0, shade=0, glow=0, within=e)
    head = spline([(-58, -116), (-48, -152), (0, -166), (48, -152), (58, -116), (40, -84), (0, -74), (-40, -84)], closed=True, n=8)
    h = k.shape(head, fur, line=6.0, shade=0.24, glow=0.18)
    for x in (-18, 0, 18):
        k.stroke([(x, -164), (x * 0.8, -146)], 5.0, colour=dark, within=h)
    k.shape(spline([(-26, -104), (0, -116), (26, -104), (20, -84), (0, -78), (-20, -84)], closed=True, n=6), cream, line=0, shade=0,
            glow=0, within=h)
    for side in (-1, 1):
        k.shape(oval(side * 24, -122, 11, 13), (120, 196, 110), line=4.0, shade=0, glow=0)
        k.shape(oval(side * 24, -122, 5, 10), (30, 26, 28), line=0, shade=0, glow=0)
        k.shape(oval(side * 24 - 3, -127, 3, 3), (255, 255, 255), line=0, shade=0, glow=0)
    k.shape([(-5, -104), (5, -104), (0, -98)], pink, line=2.4, shade=0, glow=0)
    k.stroke(spline([(-9, -92), (-4, -88), (0, -96), (4, -88), (9, -92)], n=5), 2.6)
    return dict(body=k.sprite(), tail=t.sprite())


MOUTHS = paint_mouths()
VIOLIN, BOW = paint_violin(), paint_bow()
NOTES = {"one": paint_note(), "two": paint_note(True)}
MARKS = {"?": paint_mark("?"), "!": paint_mark("!")}
STAR, PAW, KITTEN = paint_sparkle(), paint_paw(), paint_kitten()

# ---------------------------------------------------------------- from a pose to a frame
BASE = dict(
    x=0.0, y=0.0, lean=0.0, squash=0.0,   # the whole of him: moved, leaned about his feet, squashed
    sit=0.0,                              # 1: sat on the floor, his short legs out in front
    tilt=0.0, nod=0.0, head_x=0.0,        # his head: turned about the neck, moved down, moved sideways
    face=(0.0, 0.0),                      # his features moved on his face: a little of a turn of the head
    shut=0.0, eyes="blink",               # how far his eyes are closed, and how: "blink" or "smile" (^ ^)
    look=(0.0, 0.0),                      # where his eyes look, in picture units
    wide=0.0,                             # 1: eyes wide
    brows=(0.0, 0.0),                     # the brows: raised (units), and knit (degrees)
    mouth="smile", open=1.0,              # "smile" (as drawn), "open", "o", "grit"; how far a painted mouth is open
    hat=(0.0, 0.0, 0.0),                  # his hat: lifted (units), tipped (degrees), slid sideways
    arm_r=0.0, hand_r=0.0,                # the waving arm about its shoulder (degrees, down is positive); its hand about the wrist
    glass=True,                           # whether he has his magnifying glass
    glass_up=0.0,                         # 0: held at his chest, as in the picture; 1: raised to where glass_to says
    glass_to=None,                        # where its middle goes when raised (None: to his eye)
    glass_turn=0.0,                       # the glass turned in his fist, in degrees
    arm_l=0.0,                            # that arm swung about its shoulder, in degrees, on top of the raising
    see=0.0,                              # 1: the glass is seen through, and what is behind it is seen larger
    twinkle=1.0,                          # how big the two sparkles on the glass are (1: as drawn)
    leg_l=(0.0, 0.0, 0.0), leg_r=(0.0, 0.0, 0.0),   # each leg: moved (x, y) and turned (degrees)
    flare=0.0, lift=0.0, swing=0.0,       # the coat's hem: spread, blown up, swung sideways
    violin=None,                          # (x, y, turned): he holds it under his chin with the waving hand
    bow=None,                             # (slid along itself, turned): in the fist that usually holds the glass
    notes=(),                             # (x, y, size, how solid, turned, "one"/"two")
    marks=(),                             # ("?" or "!", x, y, size, how solid, turned)
    stars=(),                             # sparkles: (x, y, size, how solid, turned)
    paws=(),                              # paw prints on the floor: (x, how solid, turned)
    kitten=None,                          # (x, y, size, squashed, tail swung, how solid, "floor"/"hat")
    held=1,                               # how many thirtieths of a second each picture is held (3: the clip runs at 10 frames a second)
)

VIEW = (-300.0, -360.0, 1650.0, 1340.0)   # the part of the picture's space a frame can show
DENSITY = 295.0 / TALL                    # saved pixels to a picture unit: he stands 295 pixels tall
SIT_DROP = 46.0                           # how far he comes down to sit
SIT_LEGS = 30.0                           # sitting, how far each leg turns out,
SIT_SHORT = 0.5                           # and how short it is drawn: it points towards us
ARM_AXIS = ((WRIST_R[0] - SHOULDER_R[0]) / 83.2, (WRIST_R[1] - SHOULDER_R[1]) / 83.2)
LENS_FAR = math.hypot(LENS[0] - GRIP[0], LENS[1] - GRIP[1])                      # from the fist to the middle of the glass
LENS_ANGLE = math.degrees(math.atan2(LENS[1] - GRIP[1], LENS[0] - GRIP[0]))      # and which way that is
SLEEVE_ANGLE = 37.0                       # which way the fist is from the middle of that sleeve, in the picture
NEARER = 0.2                              # raised, his arm and the glass are drawn this much larger: they come towards us


def body_matrix(p):
    q = p["squash"]
    return matrix(move=(p["x"], p["y"]), rotate=p["lean"], about=(CENTRE, FLOOR), scale=(1 + q * 0.6, 1 - q))


def head_matrix(p):
    return matrix(move=(p["head_x"], p["nod"]), rotate=p["tilt"], about=NECK)


def hat_matrix(p):
    up, tip, across = p["hat"]
    return matrix(move=(across, -up), rotate=tip, about=HAT)


def glass_arm(p):
    """Where the arm that holds the glass is: the sleeve's matrix, the matrix of the fist and
    the glass, and how far forward the arm has come (0 to 1).

    Raised, the glass points from where the sleeve leaves the coat's flap towards `glass_to`
    (or his eye), with its middle there and the fist under it, and the sleeve is turned about
    the fist so that it lies between the fist and the flap. On the way the fist goes up in a
    shallow curve. His arm in the picture is far too short for that, as a chibi's is: so the
    sleeve does not stay joined to his shoulder. The end of it that was tucked under the flap
    fades out instead (see layers()), as if it still went in under there, and arm and glass
    are drawn a little larger, as things are that come towards us."""
    u = p["glass_up"]
    swing = matrix(rotate=p["arm_l"], about=SHOULDER_L)
    sleeve = hand = swing
    if u > 0:
        target = p["glass_to"] or art.apply(head_matrix(p), EYES["eye_l"]["iris"])
        way = math.atan2(target[1] - ARM_ROOT[1], target[0] - ARM_ROOT[0])
        size = 1 + NEARER * u
        far = LENS_FAR * (1 + NEARER)
        fist = (target[0] - far * math.cos(way), target[1] - far * math.sin(way))          # where the fist ends up
        bend = 4 * u * (1 - u) * -26.0                                                     # out to the side on the way
        move = (lerp(GRIP[0], fist[0], u) + bend - GRIP[0], lerp(GRIP[1], fist[1], u) - GRIP[1])
        way = math.degrees(way)
        hand = swing @ matrix(move=move, rotate=((way - LENS_ANGLE + 180) % 360 - 180) * u, about=GRIP, scale=size)
        sleeve = swing @ matrix(move=move, rotate=((way - SLEEVE_ANGLE + 180) % 360 - 180) * u, about=GRIP, scale=size)
    return sleeve, hand @ matrix(rotate=p["glass_turn"], about=GRIP), smooth(u, 0.0, 0.3)


def layers(pose):
    """Everything to draw for a pose, back to front."""
    p = {**BASE, **pose}
    sit = p["sit"]
    B = body_matrix(p) @ matrix(move=(0.0, sit * SIT_DROP))
    head = B @ head_matrix(p)
    feat = head @ matrix(move=p["face"])
    hat = head @ hat_matrix(p)
    back, front = [], []

    for x, alpha, turn in p["paws"]:
        back.append(Layer(PAW, matrix(move=(x, FLOOR - 8), rotate=turn, scale=(1.5, 0.95)), alpha=alpha))
    for kind, x, y, size, alpha, turn in p["marks"]:
        front.append(Layer(MARKS[kind], matrix(move=(x, y), rotate=turn, scale=size), alpha=alpha))
    for x, y, size, alpha, turn in p["stars"]:
        front.append(Layer(STAR, matrix(move=(x, y), rotate=turn, scale=size), alpha=alpha))
    for x, y, size, alpha, turn, kind in p["notes"]:
        front.append(Layer(NOTES[kind], matrix(move=(x, y), rotate=turn, scale=size), alpha=alpha))

    def leg(name, hip, how, out):
        dx, dy, turn = how
        return Layer(S[name], B @ matrix(move=(dx, dy), rotate=turn + out * SIT_LEGS * sit, about=hip,
                                         scale=(1 + 0.04 * sit, 1 - (1 - SIT_SHORT) * sit)))

    def eye(name, m, alpha=1.0, inside=None):
        e = EYES[name]
        gaze = Warp()
        if p["look"] != (0.0, 0.0):
            gaze.follow(both(disc(e["iris"], e["r"] * 0.55, e["r"] * 1.3), under_curve(e["lid"], 5.0)), matrix(move=p["look"]))
        grown = matrix(scale=1 + 0.08 * p["wide"], about=e["iris"])
        return Layer(S[name], m @ grown, Chain(gaze, Lid(e["lid"], e["low"], p["shut"], p["eyes"])), alpha=alpha, inside=inside)

    def brow(name, middle, side, m, alpha=1.0, inside=None):
        up, knit = p["brows"]
        return Layer(S[name], m @ matrix(move=(0, -up), rotate=side * knit, about=middle), alpha=alpha, inside=inside)

    # The coat's hem spreads, lifts and swings; sitting, it settles round him.
    coat = Warp()
    fl, up, sw = p["flare"] + 18 * sit, p["lift"], p["swing"]
    if fl or up or sw:
        down = beyond((0, 690), (0, 836))
        coat.follow(both(down, beyond((540, 0), (400, 0))), matrix(move=(sw - fl, -up)))
        coat.follow(both(down, beyond((500, 0), (640, 0))), matrix(move=(sw + fl, -up)))

    # The waving arm turns at the shoulder: its end at the seam stays put, the rest swings.
    arm_r = Warp()
    if p["hand_r"]:
        arm_r.follow(beyond((WRIST_R[0] - 3, WRIST_R[1] + 9), (WRIST_R[0] + 3, WRIST_R[1] - 8)), matrix(rotate=p["hand_r"], about=WRIST_R))
    swing_r = Warp()
    if p["arm_r"]:
        a = (SHOULDER_R[0] + 2 * ARM_AXIS[0], SHOULDER_R[1] + 2 * ARM_AXIS[1])
        b = (SHOULDER_R[0] + 34 * ARM_AXIS[0], SHOULDER_R[1] + 34 * ARM_AXIS[1])
        swing_r.follow(beyond(a, b), matrix(rotate=p["arm_r"], about=SHOULDER_R))
    arm_right = Layer(S["arm_r"], B, Chain(arm_r, swing_r))

    sleeve, glass, forward = glass_arm(p)
    fist = glass
    lapel = Layer(S["lapel_l"], B)
    out = [leg("leg_l", HIP_L, p["leg_l"], 1), leg("leg_r", HIP_R, p["leg_r"], -1), Layer(S["coat"], B, coat), lapel]
    out += [Layer(S["hat_back"], hat), Layer(S["head"], head), brow("brow_l", BROW_L, 1, feat), brow("brow_r", BROW_R, -1, feat),
            eye("eye_l", feat), eye("eye_r", feat)]
    if p["mouth"] == "smile" or p["open"] < 0.12:
        out.append(Layer(S["mouth"], feat))
    else:
        grow_ = max(0.25, min(1.0, p["open"]))
        out.append(Layer(MOUTHS[p["mouth"]], feat @ matrix(scale=(0.88 + 0.12 * grow_, grow_), about=(MOUTH[0], MOUTH[1] - 8))))
    out.append(Layer(S["hat"], hat))
    if p["kitten"] and p["kitten"][6] == "hat":
        kx, ky, size, squash, tail, alpha, _ = p["kitten"]
        at = art.apply(hat, (472.0 + kx, 86.0 + ky))
        place = matrix(move=at, rotate=p["tilt"] + p["hat"][1], scale=(size * (1 + squash * 0.5), size * (1 - squash)))
        out += [Layer(KITTEN["tail"], place @ matrix(rotate=tail, about=(8, 0)), alpha=alpha), Layer(KITTEN["body"], place, alpha=alpha)]
    # The sleeve that holds the glass comes out from under the coat's flap. Raised, it comes
    # forward, in front of the flap and of everything else, and the end that was under the
    # flap fades out.
    edge = [(x, y + lerp(-3.0, 12.0, forward)) for x, y in FLAP_EDGE]
    tucked = Fade(under_curve(edge, lerp(2.0, 14.0, forward))) if forward > 0 else None
    out.append(Layer(S["arm_l"], B @ sleeve, tucked, outside=lapel, hide=1.0 - forward))
    if p["glass"]:
        lens = Layer(S["lens"], B @ glass, alpha=1.0 - 0.72 * p["see"])
        if p["see"] > 0:
            # What is behind the glass, seen larger through it: his face and his eye.
            middle = art.apply(B @ glass, LENS)
            big = matrix(scale=1.22, about=middle)
            window = Layer(S["lens"], B @ glass)
            out += [Layer(S["head"], big @ head, alpha=p["see"], inside=window),
                    brow("brow_l", BROW_L, 1, big @ feat, p["see"], window), eye("eye_l", big @ feat, p["see"], window)]
        out += [lens, Layer(S["glass"], B @ glass), Layer(S["hand_l"], B @ fist)]
        if p["twinkle"] > 0:
            for name, at in (("glint_a", (397.0, 613.0)), ("glint_b", (481.0, 626.0))):
                out.append(Layer(S[name], B @ glass @ matrix(scale=p["twinkle"], about=at)))
    else:
        if p["bow"]:
            slide, turn = p["bow"]
            out.append(Layer(BOW, B @ fist @ matrix(move=GRIP, rotate=turn) @ matrix(move=(slide, 0.0), scale=0.92)))
        out.append(Layer(S["hand_l"], B @ fist))
    out.append(arm_right)
    if p["violin"]:
        vx, vy, turn = p["violin"]
        out.append(Layer(VIOLIN, B @ matrix(move=(vx, vy), rotate=turn, scale=0.82), outside=Layer(S["head"], head)))
    if p["kitten"] and p["kitten"][6] == "floor":
        kx, ky, size, squash, tail, alpha, _ = p["kitten"]
        place = matrix(move=(kx, ky), scale=(size * (1 + squash * 0.5), size * (1 - squash)))
        front = [Layer(KITTEN["tail"], place @ matrix(rotate=tail, about=(8, 0)), alpha=alpha), Layer(KITTEN["body"], place, alpha=alpha)] + front
    return back + out + front


def render(pose, density=DENSITY):
    """One frame: Sherlock in `pose`, as an RGBA array of the whole view."""
    return art.Stage(VIEW, density).render(layers(pose))


# ---------------------------------------------------------------- what Sherlock does
REST = 32.0                               # the waving arm at rest: held out, below the wave of the picture


def blink(t, times, length=0.2):
    """How far the eyes are shut at time t, blinking at each of `times`: shut fast, open slower."""
    for b in times:
        u = (t - b) / length
        if 0.0 <= u < 1.0:
            return smooth(u, 0.0, 0.25) if u < 0.25 else (1.0 if u < 0.5 else 1.0 - smooth(u, 0.5, 1.0))
    return 0.0


def steps(t, period, high=22.0, turn=6.0):
    """Two legs stepping in turn: each lifts once a period, half a period apart."""
    s = math.sin(2 * math.pi * t / period)
    up_l, up_r = max(0.0, s) ** 2, max(0.0, -s) ** 2
    return (-3 * up_l, -high * up_l, turn * up_l), (3 * up_r, -high * up_r, -turn * up_r)


def idle(t):
    """Standing with his glass at his chest. He blinks; raises the glass to his eye, which
    swims up large behind it, and looks about through it; lowers it; and later waves, with a
    smile."""
    p = dict(arm_r=REST, shut=blink(t, (0.7, 4.85, 7.5)))
    peer = bump(t, 1.3, 0.6, 1.9, 0.6)                        # the glass to his eye
    if peer > 0:
        about = math.sin(2 * math.pi * (t - 2.0) / 1.7) * smooth(t, 1.95, 2.3) * (1 - smooth(t, 3.5, 3.8))
        flash = bump(t, 1.8, 0.1, 0.05, 0.3)
        p.update(glass_up=peer, see=smooth(peer, 0.7, 1.0), tilt=-8 * peer + 2 * about, nod=10 * peer, look=(6 * about, 2 * peer),
                 brows=(3 * peer, 0.0), glass_turn=3 * about * peer, twinkle=1 + 0.5 * flash)
    hello = bump(t, 5.4, 0.42, 1.0, 0.48)                     # the wave of the picture
    if hello > 0:
        wag = math.sin(2 * math.pi * (t - 5.8) / 0.4) * smooth(t, 5.76, 5.94) * (1 - smooth(t, 6.6, 6.8))
        happy = smooth(t, 5.72, 5.92) * (1 - smooth(t, 6.66, 6.86))
        p.update(arm_r=lerp(REST, -4.0, hello), hand_r=-14 * wag, tilt=4.5 * hello)
        if happy > 0:
            p.update(shut=happy, eyes="smile")
    return p


def walk(t, period=0.6):
    """A toddling walk, rocking from foot to foot, his glass at the ready."""
    w = 2 * math.pi * t / period
    s = math.sin(w)
    leg_l, leg_r = steps(t, period, 24.0, 7.0)
    return dict(arm_r=REST + 6 + 5 * s, arm_l=4 * s, lean=2.0 + 2.4 * s, y=-8 * math.sin(w) ** 2, leg_l=leg_l, leg_r=leg_r,
                tilt=-2.2 * s, look=(5.0, 0.0), face=(3.0, 0.0), hat=(3.5 * math.sin(w + 0.5) ** 2, 0.0, 0.0), swing=-5 + 5 * math.cos(w))


def sitting(t):
    """Sat on the floor with his feet out. He turns his glass on his boots and looks them over,
    tapping his toes; finds nothing; and smiles."""
    p = dict(sit=1.0, arm_r=REST + 12, shut=blink(t, (0.6, 5.3)))
    study = bump(t, 1.1, 0.6, 1.9, 0.6)
    if study > 0:
        about = math.sin(2 * math.pi * (t - 1.7) / 1.5) * smooth(t, 1.7, 2.0) * (1 - smooth(t, 3.3, 3.6))
        tap = max(0.0, math.sin(2 * math.pi * (t - 2.0) / 0.5)) ** 2 * smooth(t, 2.0, 2.1) * (1 - smooth(t, 3.0, 3.1))
        p.update(glass_up=study, glass_to=(430 + 40 * about, 828.0), nod=13 * study, tilt=-6 * study + 2 * about,
                 look=(-3 + 5 * about, 7 * study), leg_l=(0.0, 0.0, 7 * tap), leg_r=(0.0, 0.0, -7 * tap * (about > 0)))
    pleased = bump(t, 4.2, 0.2, 0.6, 0.25)
    if pleased > 0:
        p.update(shut=pleased, eyes="smile", tilt=4 * pleased)
    return p


def asleep(t):
    """Dozing where he sits, his hat slipped down over his brow. Now and then his head sinks
    and he rights it."""
    sink = smoother(t, 0.6, 2.2) * (1 - smoother(t, 2.3, 2.9))
    return dict(sit=1.0, arm_r=REST + 30, arm_l=12.0, shut=1.0, hat=(-38 - 6 * sink, 6 + 2 * sink, 3.0), tilt=-5 - 4 * sink,
                nod=8 + 10 * sink, twinkle=0.0)


def dance(t):
    """The clip shown during every built-in dance move: his glass held up beside his head and
    waved on the beat, with a grin."""
    w = 2 * math.pi * t
    out = 0.5 + 0.5 * math.cos(2 * w)                         # 1 on each beat
    s = math.sin(w)
    leg_l, leg_r = steps(t, 1.0, 10.0, 3.0)
    return dict(glass_up=1.0, glass_to=(282 + 20 * s, 404 - 34 * out), glass_turn=-8 * s, arm_r=lerp(REST + 10, -12, out),
                hand_r=9 * math.sin(2 * w), tilt=5 * s, shut=1.0, eyes="smile", mouth="open", open=0.75 + 0.25 * out, brows=(3.0, 0.0),
                leg_l=leg_l, leg_r=leg_r, hat=(5 * out, 0.0, 0.0), twinkle=1 + 0.35 * out, flare=5 * out)


def violin_solo(t):
    """Violin Solo, eight beats: he plays with his eyes closed, swaying, and the notes float up."""
    sway = math.sin(2 * math.pi * t / 2.0)
    stroke = math.sin(2 * math.pi * t / 1.0)                  # the bow goes down and up once every two beats
    arm = -45 - 9 * stroke
    notes = []
    for k in range(8):                                        # a note on every beat, rising and fading
        age = (t - 0.5 * k) % 4.0
        if age < 1.5:
            u = age / 1.5
            notes.append((720 + 90 * u + 26 * math.sin(3 * u + k), 470 - 250 * u, 0.55 + 0.4 * smooth(u, 0.0, 0.25),
                          smooth(u, 0.0, 0.12) * (1 - smooth(u, 0.6, 1.0)), -14 + 22 * math.sin(2 * u + k), "two" if k % 3 == 1 else "one"))
    return dict(glass=False, arm_r=50 + 2 * sway, violin=(578.0, 560.0, 18.0), arm_l=arm, bow=(-42 + 44 * stroke, -17.0 - arm),
                shut=1.0, brows=(2.5, 0.0), lean=2.6 * sway, tilt=4.5 * math.sin(2 * math.pi * t / 2.0 + 0.7), swing=-4 * sway,
                notes=tuple(notes))


def burst(t, at, x, y, count=6, reach=120.0):
    """Sparkles flying out from (x, y) at time `at`."""
    age = t - at
    if not 0.0 <= age < 0.7:
        return ()
    u = smooth(age, 0.0, 0.7)
    out = []
    for i in range(count):
        a = 2 * math.pi * (i / count) + 0.4
        out.append((x + reach * (0.35 + 0.65 * u) * math.cos(a), y + reach * (0.35 + 0.65 * u) * math.sin(a) * 0.8,
                    0.75 * smooth(age, 0.0, 0.1) * (1 - 0.5 * u), smooth(age, 0.0, 0.08) * (1 - smooth(age, 0.4, 0.7)), 40 * age + 30 * i))
    return tuple(out)


def elementary(t):
    """Elementary!, eight beats: he puzzles, a hand at his hat, under a "?"; then it comes to
    him: "!", sparkles, a hop, and his glass held high."""
    p = dict(arm_r=REST)
    puzzle = bump(t, 0.0, 0.4, 1.5, 0.25)
    got = bump(t, 2.05, 0.2, 1.1, 0.5)
    if puzzle > 0:
        scratch = math.sin(2 * math.pi * (t - 0.4) / 0.36) * smooth(t, 0.4, 0.6) * (1 - smooth(t, 1.6, 1.9))
        p.update(arm_r=lerp(REST, -38, puzzle), hand_r=-8 * puzzle + 6 * scratch, tilt=6 * puzzle, look=(4 * puzzle, -5 * puzzle),
                 brows=(4 * puzzle, 6 * puzzle), hat=(0.0, 1.5 * scratch, 0.0),
                 marks=(("?", 668.0, 78 - 12 * puzzle + 5 * math.sin(2 * math.pi * t / 0.9), 0.4 + 0.6 * smooth(puzzle, 0.0, 0.6),
                         smooth(puzzle, 0.1, 0.6), 8.0),))
    if got > 0:
        hop = math.sin(math.pi * ramp(t, 2.3, 2.9)) ** 2 if 2.3 < t < 2.9 else 0.0
        land = bump(t, 2.9, 0.08, 0.0, 0.22)
        pop = smooth(t, 2.05, 2.2) + 0.25 * bump(t, 2.12, 0.08, 0.0, 0.14)
        p.update(arm_r=lerp(p["arm_r"], -16, got), glass_up=got, glass_to=(318.0, 318.0), y=-58 * hop, squash=0.07 * land - 0.03 * hop,
                 wide=1 - smooth(t, 2.35, 2.6), mouth="open", open=got, hat=(10 * hop - 6 * land, 0.0, 0.0), twinkle=1 + 0.5 * got,
                 marks=(("!", 640.0, 70 - 58 * hop, pop * (1 - 0.3 * smooth(t, 3.2, 3.6)), smooth(t, 2.05, 2.15) * (1 - smooth(t, 3.25, 3.6)), 0.0),),
                 stars=burst(t, 2.1, 640.0, 20.0))
        if t > 2.45:
            happy = smooth(t, 2.45, 2.65) * (1 - smooth(t, 3.3, 3.55))
            p.update(shut=happy, eyes="smile", wide=0.0)
    return p


# ---- On the Case: paw prints, a search, and the kitten that made them
CASE_PRINTS = (640.0, 760.0, 880.0, 1000.0)                  # where the paw prints are
CASE_WALK = 230.0                                            # how far he follows them
CASE_CAT = 1050.0                                            # where the kitten sits


def hop_arc(u, a, b, high):
    """A point on a jump from a to b (u from 0 to 1), `high` units above the straight line."""
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u) - high * math.sin(math.pi * u)


def on_the_case(t):
    """On the Case, 9.6 seconds: paw prints appear; he follows them through his glass, to the
    kitten that made them. The kitten jumps up onto his hat; he carries it home; it hops down
    and scampers off, and he waves it goodbye."""
    p = dict(arm_r=REST)
    paws = []
    for k, x in enumerate(CASE_PRINTS):
        seen = smooth(t, 0.15 + 0.25 * k, 0.3 + 0.25 * k) * (1 - smooth(t, 6.0, 7.0))
        if seen > 0:
            paws.append((x, seen, -12.0 if k % 2 else 12.0))
    p["paws"] = tuple(paws)
    # He goes out along the prints (1.9 to 4.1 s) and comes home again (5.9 to 8.2 s).
    there = smoother(t, 1.9, 4.1)
    home = smoother(t, 5.9, 8.2)
    x = CASE_WALK * (there - home)
    walking = (smooth(t, 1.9, 2.1) * (1 - smooth(t, 3.9, 4.1))) + (smooth(t, 5.9, 6.1) * (1 - smooth(t, 8.0, 8.2)))
    leg_l, leg_r = steps(t, 0.6, 22.0 * walking, 6.0 * walking)
    bob = math.sin(2 * math.pi * t / 0.6)
    p.update(x=x, leg_l=leg_l, leg_r=leg_r, y=-6 * walking * bob * bob, lean=(4 * there * (1 - smooth(t, 4.1, 4.5)) - 2 * home * (1 - smooth(t, 8.0, 8.3))) * walking + 2 * bob * walking)
    spotted = bump(t, 0.5, 0.15, 0.6, 0.3)                    # he sees the prints
    if spotted > 0:
        p.update(wide=spotted, look=(6 * spotted, 5 * spotted), brows=(5 * spotted, 0.0),
                 marks=(("!", 640.0, 66.0, 0.5 + 0.5 * smooth(spotted, 0, 0.5), smooth(spotted, 0.0, 0.4), 0.0),))
    search = bump(t, 1.3, 0.55, 2.2, 0.5)                     # the glass to his eye, all the way there
    if search > 0:
        about = math.sin(2 * math.pi * (t - 1.9) / 1.2) * walking
        p.update(glass_up=search, see=smooth(search, 0.7, 1.0), tilt=-8 * search, nod=11 * search, look=(5 + 2 * about, 4.0),
                 squash=0.04 * search * walking)
    # The kitten: it sits at the end of the prints, jumps onto his hat, rides home, hops off.
    tail = 14 * math.sin(2 * math.pi * t / 0.9)
    cat = None
    if 3.2 <= t < 5.0:
        arrive = smooth(t, 3.2, 3.5)
        mew = bump(t, 4.45, 0.08, 0.05, 0.2)
        cat = (CENTRE + CASE_CAT - 512, FLOOR - 2, 0.8, 0.06 * mew - 0.05 * (1 - arrive), tail, arrive, "floor")
    elif 5.0 <= t < 5.8:                                      # up onto his hat
        u = smooth(t, 5.0, 5.8)
        kx, ky = hop_arc(u, (CENTRE + CASE_CAT - 512, FLOOR - 2), (472.0 + CASE_WALK, 86.0), 330.0)
        cat = (kx, ky, 0.8, -0.1 * math.sin(math.pi * u), tail, 1.0, "floor")
    elif 5.8 <= t < 8.3:                                      # riding
        landed = bump(t, 5.8, 0.1, 0.0, 0.3)
        cat = (0.0, 0.0, 0.8, 0.12 * landed, tail, 1.0, "hat")
        p["hat"] = (-9 * landed, 0.0, 0.0)
        p["nod"] = p.get("nod", 0.0) + 6 * landed
    elif 8.3 <= t < 8.9:                                      # down again
        u = smooth(t, 8.3, 8.9)
        kx, ky = hop_arc(u, (472.0, 86.0), (250.0, FLOOR - 2), 130.0)
        cat = (kx, ky, 0.8, -0.08 * math.sin(math.pi * u), tail, 1.0, "floor")
    elif 8.9 <= t < 9.45:                                     # and away
        u = (t - 8.9) / 0.55
        cat = (250 - 330 * smooth(u, 0.0, 1.0), FLOOR - 2 - 46 * abs(math.sin(2 * math.pi * u)), 0.8, 0.0, tail, 1 - smooth(u, 0.45, 1.0), "floor")
    p["kitten"] = cat
    found = bump(t, 4.2, 0.3, 4.0, 0.3)                       # pleased with himself, from the finding to the parting
    if found > 0 and t < 8.6:
        joy = smooth(t, 4.55, 4.75) * (1 - smooth(t, 4.95, 5.1)) + smooth(t, 6.0, 6.2) * (1 - smooth(t, 8.2, 8.4))
        if joy > 0:
            p.update(shut=min(1.0, joy), eyes="smile")
        if 4.5 < t < 5.1:
            p.update(mouth="open", open=smooth(t, 4.5, 4.65) * (1 - smooth(t, 4.95, 5.1)))
            p["stars"] = burst(t, 4.45, 640.0 + CASE_WALK, 40.0, 5, 100.0)
        if 5.0 <= t < 5.8:
            p.update(look=(6.0, -6 * smooth(t, 5.3, 5.8)), brows=(5.0, 0.0), wide=0.6)
    bye = bump(t, 8.55, 0.3, 0.45, 0.3)                       # he waves it goodbye
    if bye > 0:
        wag = math.sin(2 * math.pi * (t - 8.85) / 0.36) * smooth(t, 8.85, 8.95) * (1 - smooth(t, 9.25, 9.4))
        p.update(arm_r=lerp(REST, -4.0, bye), hand_r=-14 * wag, look=(-6 * bye, 3 * bye), tilt=-3 * bye)
    return p


def carried(t, period=0.8):
    """Picked up: arms flailing, legs kicking, eyes wide, his hat bobbing."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(arm_r=-6 + 24 * s, hand_r=9 * c, arm_l=-10 + 12 * c, glass_turn=6 * s, lean=2.6 * s, tilt=-2.5 * s, wide=1.0,
                brows=(6.0, -3.0), mouth="o", leg_l=(0, 0, 11 * s + 3), leg_r=(0, 0, 11 * c - 3), hat=(4 + 4 * c * c, 3 * s, 0.0),
                swing=9 * s, flare=5.0)


def falling(t, period=0.4):
    """Dropping through the air: arms up, eyes wide, his hat lifting off his head and his coat
    blown up."""
    w = 2 * math.pi * t / period
    s, c = math.sin(w), math.cos(w)
    return dict(arm_r=-40 + 5 * s, hand_r=8 * c, glass_up=0.85, glass_to=(262 + 6 * c, 430 + 8 * s), wide=1.0, brows=(7.0, -4.0),
                mouth="o", leg_l=(0, 0, 13 + 4 * s), leg_r=(0, 0, -13 - 4 * c), tilt=2 * s, hat=(40 + 6 * s, -6 + 3 * c, 0.0),
                lift=30 + 5 * s, flare=22 + 4 * c)


# ---- Fishing: the app draws the rod, the line, the float, the pond and the catch. He holds the
# rod in his waving hand, at the clip's "grip" in character.json, and his palm stays there in
# every frame: the rod is drawn from that point. His glass stays in his other hand, at his chest.
PALM = (745.0, 546.0)                     # the middle of the waving hand's palm, in the picture, where he holds the rod
HOLD_GRIP = (757.0, 648.0)                # where his palm is while he waits for a bite: his arm held out, lower than at rest
REEL_GRIP = (723.5, 587.5)                # and while he reels in: leaning back, his arm raised, so higher and nearer him


def reach(pose, grip):
    """The turn of the waving arm (arm_r) that points his palm at `grip`, with the rest of the
    pose as it is: he breathes or leans, and the arm turns at the shoulder to keep his hand
    where it was. (An arm does not stretch, so when a lean takes his shoulder back, his hand
    comes back a little way with it, as a hand does that tugs.)"""
    p = {**BASE, **pose}
    gx, gy = art.apply(np.linalg.inv(body_matrix(p) @ matrix(move=(0.0, p["sit"] * SIT_DROP))), grip)
    hx, hy = art.apply(matrix(rotate=p["hand_r"], about=WRIST_R), PALM)
    sx, sy = SHOULDER_R
    turn = math.degrees(math.atan2(gy - sy, gx - sx) - math.atan2(hy - sy, hx - sx))
    return (turn + 180) % 360 - 180


def fish_hold(t):
    """Fishing, waiting for a bite: he holds the rod out over the pond in his waving hand, his
    glass at his chest in the other, and waits, breathing slowly, his eyes on the float; once
    a loop he blinks. Ten frames a second."""
    breath = math.sin(2 * math.pi * t / 4.0)                  # one slow breath a loop, in and out
    p = dict(held=3, hand_r=-5.0, squash=-0.009 * breath, nod=3.0 - 1.2 * breath, tilt=2.0, face=(3.0, 1.5), look=(6.0, 5.0),
             shut=blink(t, (2.25,), 0.3), hat=(0.8 + 0.8 * breath, 0.0, 0.0))
    p["arm_r"] = reach(p, HOLD_GRIP)
    return p


def tug(t, period=0.4):
    """A tug on the rod every `period` seconds: a quick pull, from 0 to 1, and a slower give."""
    u = (t % period) / period
    return smoother(u, 0.0, 0.35) * (1.0 - smoother(u, 0.35, 1.0))


def fish_reel(t):
    """Fishing, reeling in a catch: leaning back, his eyes screwed up and his teeth gritted, he
    gives the rod a tug twice a loop; his head goes back with each, and his hat after it.
    Fifteen frames a second."""
    pull, late = tug(t), tug(t - 0.05)                         # (his hat a moment after his head)
    p = dict(held=2, hand_r=-15.0, lean=-5.5 - 1.6 * pull, squash=0.008 * pull, tilt=-3.0 - 3.0 * pull, nod=1.5 * pull,
             face=(2.0, 0.0), look=(4.0, 3.0), shut=0.78 + 0.14 * pull, brows=(-3.0 - 2.0 * pull, 12.0 + 4.0 * pull),
             mouth="grit", hat=(1.5 * late, -2.5 * late, -1.0 * late), arm_l=-4.0 * pull, leg_l=(-4.0, 0.0, 3.0),
             leg_r=(6.0, 0.0, -4.0))
    p["arm_r"] = reach(p, REEL_GRIP)
    return p


def prepare(poses, fps, loops):
    """Follow-through: the hem of his coat trails behind his movements and settles after them. A
    clip whose poses are `held` for more than a thirtieth of a second then shows each of them
    for that long, follow-through and all, so each picture is saved once (the fishing clips)."""
    lean = art.motion(poses, "lean", fps, loops)
    for p, v in zip(poses, lean):
        p["_lean"] = v
    springs = {
        "swing": (lambda p, i: p.get("swing", 0.0) - 0.4 * p["_lean"], 2.1, 0.45),
        "flare": (lambda p, i: p.get("flare", 0.0), 2.6, 0.5),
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
    "dance": ("Glass Wave", dance, 1.0, 1.0),
    "dance_violin_solo": ("Violin Solo", violin_solo, 4.0, 0.7),
    "dance_elementary": ("Elementary!", elementary, 4.0, 0.7),
    "dance_on_the_case": ("On the Case", on_the_case, 9.6, 0.6),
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
TARGET_HEIGHT = 172                       # how tall he stands on screen, in pixels at 100%

SHOWCASE = [
    # The picture in the README (docs/sherlock.png): name, clip, the moment shown (s), and the
    # colour of the ring under a dance.
    ("Idle", "idle", 0.0, None),
    ("Looking through his glass", "idle", 2.8, None),
    ("Walking", "walk", 0.15, None),
    ("Glass Wave (every dance move)", "dance", 0.0, (214, 170, 90)),
    ("Violin Solo", "dance_violin_solo", 1.2, (150, 110, 220)),
    ("Elementary!", "dance_elementary", 2.6, (90, 190, 220)),
    ("On the Case", "dance_on_the_case", 7.0, (230, 150, 110)),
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
        art.showcase(PACK.parent.parent / "docs" / "sherlock.png", SHOWCASE, CLIPS, render, VIEW, (CENTRE, FLOOR), STANDING,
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
    art.build_pack(PACK, "Sherlock", CLIPS, render, VIEW, (CENTRE, FLOOR), DENSITY, STANDING, TARGET_HEIGHT, prepare=prepare,
                   only=only, sheet=HERE / "sheet.png" if "--sheet" in args else None, points=POINTS)


if __name__ == "__main__":
    main()
