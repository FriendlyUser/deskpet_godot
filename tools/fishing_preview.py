#!/usr/bin/env python3
"""Shows a buddy's fishing clips the way the app will draw them: frames of fish_hold and
fish_reel side by side, each with the fishing rod drawn from the clip's "grip" point, a fist in
the colour of the hand there, and the line running down to a float on a pond in front.

    python3 tools/fishing_preview.py characters/kibo                  # writes fishing_preview.png here
    python3 tools/fishing_preview.py characters/kibo --out /tmp/kibo_fishing.png --frames 8
    python3 tools/fishing_preview.py characters/kibo --clip idle --grip 60,140
                       # tries a grip (in the clip's own frame pixels) on any clip, before the
                       # fishing clips exist: handy for choosing where the hands go
    python3 tools/fishing_preview.py characters/kibo --angle 88
                       # the rod held up, as the app holds it to land a catch (88 degrees),
                       # to watch it come to rest (75), to take it up again (80) or to cast (118)

The first picture of each row is the idle clip, for comparison. A small cross marks the grip and
a red circle the face (--no-marks leaves them out). Needs numpy and pillow.

How the app draws the rod (engine/fishing_rod.gd and ui/fishing_art.gd, which must stay the same
as ROD below): the
grip is in the clip's frame pixels, like its "anchor"; the rod runs from ROD_BUTT heights
behind the grip to ROD_LENGTH heights ahead of it, at ROD_HOLD_ANGLE degrees above level
(fish_hold) or ROD_REEL_ANGLE degrees, bent towards the line (fish_reel). A height is how tall
the buddy is in its idle clip. The rod is drawn over the buddy, and a fist in the colour of
the picture at the grip over the rod's handle, so the hand there seems to hold it. Held up, the
rod is never steeper than the angle that keeps it clear of the face ("faces" in character.json:
see steepest()).
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# The rod, in the buddy's heights and degrees (the same numbers as engine/fishing_rod.gd).
ROD_LENGTH = 1.0         # from the grip to the tip
ROD_BUTT = 0.2           # from the grip back to the end of the handle
ROD_HANDLE = 0.08        # how far the cork handle goes on past the grip
ROD_REEL_AT = 0.07       # where the reel hangs under the rod, past the grip
ROD_REEL_R = 0.034       # the reel's size
ROD_WIDTH = (0.024, 0.008)   # thick at the butt, thin at the tip
ROD_HOLD_ANGLE = 35.0    # while waiting for a bite
ROD_REEL_ANGLE = 60.0    # while reeling in
ROD_REEL_BEND = 0.22     # how far the tip bends down while reeling, in rod lengths
FIST_R = 0.042           # the fist drawn over the handle at the grip
# Where the face is taken to be when character.json does not say: this far above the "mouth", and
# this big, in heights (CharacterBase.FACE_ABOVE_MOUTH and FACE_RADIUS in the app).
FACE_ABOVE_MOUTH = 0.07
FACE_RADIUS = 0.17
DEFAULT_MOUTH = (0.0, 0.5)

CORK = (205, 168, 110)
CORK_LINE = (110, 78, 46)
BLANK = (126, 52, 40)
BLANK_LIGHT = (176, 92, 70)
BLANK_LINE = (58, 24, 20)
REEL = (150, 160, 172)
REEL_LINE = (66, 74, 86)
TIP = (240, 70, 60)
LINE = (235, 240, 245, 200)
BOBBER_TOP = (230, 50, 50)
BOBBER_BOTTOM = (250, 250, 250)
POND = (70, 130, 170)
POND_LINE = (40, 80, 110)
BACKDROP = (196, 204, 214)
SS = 3                   # drawn this many times larger, then shrunk, for smooth edges


def load_frames(folder, key, entry):
    """The frames of one clip, as RGBA pictures, from its sheet."""
    sheet = Image.open(folder / entry["file"]).convert("RGBA")
    columns, rows = entry.get("columns", 1), entry.get("rows", 1)
    count = entry.get("count", columns * rows)
    w, h = sheet.width // columns, sheet.height // rows
    return [sheet.crop(((i % columns) * w, (i // columns) * h, (i % columns + 1) * w, (i // columns + 1) * h))
            for i in range(count)]


def content_height(frames):
    """How tall the buddy is in [frames], as the app measures it (SpriteCharacter's height): from
    the highest row any of the frames draws in to the lowest, leaving out faint edges (alpha 12 or
    less), in the frames' own pixels."""
    alpha = np.max([np.asarray(f)[..., 3] for f in frames], axis=0) > 12
    rows = np.nonzero(alpha.any(axis=1))[0]
    return float(rows[-1] - rows[0] + 1) if len(rows) else float(frames[0].height)


def face_of(manifest, key):
    """Where the buddy's face is in clip `key`, as the app takes it: "faces" in character.json
    (forward of the middle, up from the feet and how far it reaches, in heights), or round its
    "mouth"."""
    face = manifest.get("faces", {}).get(key)
    if isinstance(face, list) and len(face) == 3 and face[2] > 0:
        return tuple(float(v) for v in face)
    mouth = manifest.get("mouth", DEFAULT_MOUTH)
    return (float(mouth[0]), float(mouth[1]) + FACE_ABOVE_MOUTH, FACE_RADIUS)


def steepest(grip, anchor, h, face, forward):
    """How steep the app lets the rod be, in degrees above level (FishingRod.steepest in
    engine/fishing_rod.gd): the steepest angle that keeps it clear of the face, but not below
    ROD_HOLD_ANGLE; inf when it never meets the face. The grip and anchor are in the frame's
    pixels, h pixels being a height."""
    to_f = face[0] - forward * (grip[0] - anchor[0]) / h       # (forward and up from the grip)
    to_u = face[1] - (anchor[1] - grip[1]) / h
    clear = face[2] + ROD_WIDTH[0] / 2                          # (the rod is that thick)
    reach = math.hypot(to_f, to_u)
    if reach <= clear:
        return ROD_HOLD_ANGLE
    middle = math.degrees(math.atan2(to_u, to_f))
    half = math.degrees(math.asin(clear / reach))
    if middle + half <= ROD_HOLD_ANGLE or middle - half >= 180.0:
        return math.inf
    return max(middle - half, ROD_HOLD_ANGLE)


def rod_points(grip, forward, angle, bend, h):
    """Points along the rod from the butt to the tip (a gentle curve when bent)."""
    a = math.radians(angle)
    d = (forward * math.cos(a), -math.sin(a))
    butt = (grip[0] - d[0] * ROD_BUTT * h, grip[1] - d[1] * ROD_BUTT * h)
    tip_straight = (grip[0] + d[0] * ROD_LENGTH * h, grip[1] + d[1] * ROD_LENGTH * h)
    # Bent: the tip comes down (towards the line) and the middle bows.
    down = (forward * math.sin(a) * 0.0, 1.0)
    tip = (tip_straight[0] + down[0] * bend * ROD_LENGTH * h * 0.5, tip_straight[1] + down[1] * bend * ROD_LENGTH * h)
    mid = ((butt[0] + tip_straight[0]) / 2, (butt[1] + tip_straight[1]) / 2)
    out = []
    for i in range(25):
        t = i / 24
        x = (1 - t) ** 2 * butt[0] + 2 * (1 - t) * t * mid[0] + t * t * tip[0]
        y = (1 - t) ** 2 * butt[1] + 2 * (1 - t) * t * mid[1] + t * t * tip[1]
        out.append((x, y))
    return out


def thick_line(draw, points, w0, w1, fill, outline, s):
    """A tapered stroke along `points`, from width w0 to w1, with an outline."""
    left, right = [], []
    for i, (x, y) in enumerate(points):
        x2, y2 = points[min(i + 1, len(points) - 1)]
        x1, y1 = points[max(i - 1, 0)]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = (w0 + (w1 - w0) * i / (len(points) - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    draw.polygon([(x * s, y * s) for x, y in left + right[::-1]], fill=fill, outline=outline, width=max(1, s))


def draw_rod(draw, grip, forward, angle, bend, h, s):
    pts = rod_points(grip, forward, angle, bend, h)
    total = ROD_BUTT + ROD_LENGTH
    # The handle: from the butt to ROD_HANDLE past the grip.
    handle_end = int(round((ROD_BUTT + ROD_HANDLE) / total * (len(pts) - 1)))
    w0, w1 = ROD_WIDTH[0] * h, ROD_WIDTH[1] * h
    thick_line(draw, pts[handle_end:], w0 * 0.8, w1, BLANK, BLANK_LINE, s)
    thick_line(draw, pts[:handle_end + 1], w0 * 1.25, w0 * 1.1, CORK, CORK_LINE, s)
    # The reel, hanging under the rod a little past the grip.
    i = int(round((ROD_BUTT + ROD_REEL_AT) / total * (len(pts) - 1)))
    x, y = pts[i]
    r = ROD_REEL_R * h
    draw.ellipse([(x - r) * s, (y + r * 0.3) * s, (x + r) * s, (y + r * 2.3) * s], fill=REEL, outline=REEL_LINE, width=max(1, s))
    tx, ty = pts[-1]
    draw.ellipse([(tx - 0.008 * h) * s, (ty - 0.008 * h) * s, (tx + 0.008 * h) * s, (ty + 0.008 * h) * s], fill=TIP)
    return pts[-1]


def draw_fist(draw, frame, grip, at, h, s):
    """A fist in the colour of the picture at the grip (in the frame's pixels), drawn at `at`
    (in the scene's) over the rod's handle; nothing when the picture has no hand there."""
    x, y = int(round(grip[0])), int(round(grip[1]))
    if not (0 <= x < frame.width and 0 <= y < frame.height):
        return False
    r, g, b, a = frame.getpixel((x, y))
    if a < 128:
        return False
    rr = FIST_R * h
    line = (int(r * 0.55), int(g * 0.55), int(b * 0.55))
    draw.ellipse([(at[0] - rr) * s, (at[1] - rr) * s, (at[0] + rr) * s, (at[1] + rr) * s], fill=(r, g, b), outline=line,
                 width=max(1, s))
    return True


def scene(frame, anchor, grip, forward, h, reeling, marks, face=None, angle=None):
    """One frame on a backdrop with a pond in front, the rod, the fist, the line and the float.
    The rod is at `angle` degrees (by default ROD_HOLD_ANGLE, or ROD_REEL_ANGLE while reeling), no
    steeper than keeps it clear of `face` (see face_of), which marks circles."""
    if angle is None:
        angle = ROD_REEL_ANGLE if reeling else ROD_HOLD_ANGLE
    if face is not None:
        angle = min(angle, steepest(grip, anchor, h, face, forward))
    pad_x, pad_top = int(1.9 * h), int(0.9 * h)
    w = frame.width + 2 * pad_x
    hh = frame.height + pad_top + int(0.25 * h)
    big = Image.new("RGBA", (w * SS, hh * SS), BACKDROP + (255,))
    draw = ImageDraw.Draw(big)
    ox, oy = pad_x, pad_top
    feet = (anchor[0] + ox, anchor[1] + oy)
    # The pond, on the floor ahead.
    cx = feet[0] + forward * 1.45 * h
    draw.ellipse([(cx - 0.85 * h) * SS, (feet[1] - 0.16 * h) * SS, (cx + 0.85 * h) * SS, (feet[1] + 0.12 * h) * SS],
                 fill=POND, outline=POND_LINE, width=SS)
    draw.line([0, feet[1] * SS, w * SS, feet[1] * SS], fill=(150, 156, 166), width=SS)
    big.alpha_composite(frame.resize((frame.width * SS, frame.height * SS), Image.LANCZOS), (ox * SS, oy * SS))
    g = (grip[0] + ox, grip[1] + oy)
    tip = draw_rod(draw, g, forward, angle, ROD_REEL_BEND if reeling else 0.0, h, SS)
    bob = (cx - forward * 0.25 * h, feet[1] - 0.03 * h)
    if reeling:
        draw.line([tip[0] * SS, tip[1] * SS, bob[0] * SS, bob[1] * SS], fill=LINE, width=SS)
    else:
        sag = [(tip[0] + (bob[0] - tip[0]) * t, tip[1] + (bob[1] - tip[1]) * t + 0.12 * h * math.sin(math.pi * t))
               for t in [i / 16 for i in range(17)]]
        draw.line([(x * SS, y * SS) for x, y in sag], fill=LINE, width=SS)
    r = 0.03 * h
    draw.pieslice([(bob[0] - r) * SS, (bob[1] - r) * SS, (bob[0] + r) * SS, (bob[1] + r) * SS], 180, 360, fill=BOBBER_TOP)
    draw.pieslice([(bob[0] - r) * SS, (bob[1] - r) * SS, (bob[0] + r) * SS, (bob[1] + r) * SS], 0, 180, fill=BOBBER_BOTTOM)
    held = draw_fist(draw, frame, grip, g, h, SS)
    if marks and face is not None:
        fx, fy, fr = feet[0] + forward * face[0] * h, feet[1] - face[1] * h, face[2] * h
        draw.ellipse([(fx - fr) * SS, (fy - fr) * SS, (fx + fr) * SS, (fy + fr) * SS], outline=(220, 0, 0), width=SS)
    if marks:
        k = 0.03 * h
        colour = (0, 160, 0) if held else (220, 0, 0)
        draw.line([(g[0] - k) * SS, g[1] * SS, (g[0] + k) * SS, g[1] * SS], fill=colour, width=SS)
        draw.line([g[0] * SS, (g[1] - k) * SS, g[0] * SS, (g[1] + k) * SS], fill=colour, width=SS)
    return big.resize((w, hh), Image.LANCZOS), held


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", type=Path)
    ap.add_argument("--out", type=Path, default=Path("fishing_preview.png"))
    ap.add_argument("--frames", type=int, default=6, help="frames shown of each clip")
    ap.add_argument("--clip", help="show only this clip (with --grip, any clip)")
    ap.add_argument("--grip", help="x,y in the clip's frame pixels, instead of the clip's own grip")
    ap.add_argument("--reel", action="store_true", help="with --clip: draw the rod as when reeling")
    ap.add_argument("--angle", type=float, help="hold the rod this many degrees above level (as the app "
                    "does, but never steeper than the angle that keeps it clear of the face)")
    ap.add_argument("--no-marks", action="store_true")
    args = ap.parse_args()

    manifest = json.loads((args.pack / "character.json").read_text())
    clips = manifest["clips"]
    forward = -1 if manifest.get("facing") == "left" else 1
    idle_frames = load_frames(args.pack, "idle", clips["idle"])
    idle = idle_frames[0]
    idle_h = content_height(idle_frames)
    idle_anchor = clips["idle"].get("anchor", [idle.width / 2, idle.height])
    keys = [args.clip] if args.clip else [k for k in ("fish_hold", "fish_reel") if k in clips]
    if not keys:
        raise SystemExit(f"{args.pack} has no fish_hold or fish_reel clip yet (try --clip idle --grip x,y)")
    rows, problems = [], []
    for key in keys:
        entry = clips[key]
        frames = load_frames(args.pack, key, entry)
        scale = entry.get("scale", 1.0)
        h = idle_h / scale                     # the buddy's height in this clip's own frame pixels
        anchor = entry.get("anchor") or [frames[0].width / 2, frames[0].height]
        grip = [float(v) for v in args.grip.split(",")] if args.grip else entry.get("grip")
        if grip is None:
            problems.append(f"{key} has no grip")
            continue
        reeling = key == "fish_reel" or args.reel
        face = face_of(manifest, key)
        picks = [frames[min(len(frames) - 1, i * len(frames) // args.frames)] for i in range(args.frames)]
        # The idle frame for comparison, at this clip's size, with the grip where it is from the feet.
        idle_grip = [idle_anchor[i] / scale + (grip[i] - anchor[i]) for i in (0, 1)]
        cells = [scene(idle.resize((max(1, round(idle.width / scale)), max(1, round(idle.height / scale)))),
                       [v / scale for v in idle_anchor], idle_grip, forward, h, reeling, not args.no_marks, face,
                       args.angle)[0]]
        missed = 0
        for f in picks:
            cell, held = scene(f, anchor, grip, forward, h, reeling, not args.no_marks, face, args.angle)
            cells.append(cell)
            missed += 0 if held else 1
        if missed:
            problems.append(f"{key}: in {missed} of {len(picks)} frames there is no hand under the grip")
        steep = steepest(grip, anchor, h, face, forward)
        if steep < 88.0:
            problems.append(f"{key}: held up, the rod goes no steeper than {steep:.0f} degrees, to keep clear of the "
                            f"face (the app raises it to 88 to land a catch)")
        rows.append(cells)
    unsaid = [key for key in keys if key not in manifest.get("faces", {})]
    if unsaid:
        problems.append(f"character.json's \"faces\" does not say where the face is in {' or '.join(unsaid)}: "
                        "it is taken to be round the mouth (the red circle)")
    if not rows:
        raise SystemExit("; ".join(problems))
    cw = max(c.width for r in rows for c in r)
    ch = max(c.height for r in rows for c in r)
    page = Image.new("RGB", (cw * max(len(r) for r in rows), ch * len(rows)), (60, 64, 80))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            page.paste(c.convert("RGB"), (x * cw, y * ch))
    page.save(args.out)
    print(f"{args.out}: {', '.join(keys)} ({args.frames} frames each, the idle clip first)")
    for p in problems:
        print("note:", p)


if __name__ == "__main__":
    main()
