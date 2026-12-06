#!/usr/bin/env python3
"""Says in one line what a screenshot of the Android or the iOS build shows, for the build's log.

    python3 .github/android/look.py smoke-android/1-room.png
    python3 .github/android/look.py --need-room 10 try-ios/room.png

The emulated phone has no real graphics card, and nobody is watching it, so this is how the
log tells a drawn room from a blank screen: how much of the picture is the top and the bottom
of the room's wall (it shades from one to the other), its floor, the Settings page's own
background, and the accent colour of the page's headings and switches.

With --need-room PERCENT it also fails (exit code 1) unless at least that much of every
picture is the room's wall and floor (.github/ios/try.sh asks for that).
"""
import sys

from PIL import Image

# The colours the app paints with (ui/mate_room.gd and tools/studio/studio_ui.gd).
COLOURS = {
    "wall": (0x1B, 0x1D, 0x3A),
    "wall, lower": (0x2E, 0x2A, 0x5C),
    "floor": (0x3A, 0x35, 0x70),
    "settings page": (0x1D, 0x20, 0x33),
    "accent": (0x3C, 0xF2, 0xFF),
    "black": (0, 0, 0),
}


def nearest(pixel, slack=8):
    """The name of the app colour this pixel is, or None if it is not close to any."""
    best, best_distance = None, slack + 1
    for name, colour in COLOURS.items():
        distance = max(abs(a - b) for a, b in zip(pixel, colour))
        if distance < best_distance:
            best, best_distance = name, distance
    return best


# What a drawn room is made of.
ROOM = ("wall", "wall, lower", "floor")


def main(path):
    """Says what the picture at path shows, and returns how much of it is the room, in percent."""
    image = Image.open(path).convert("RGB")
    width, height = image.size
    # Every 6th pixel each way is plenty, and quick.
    pixels = [image.getpixel((x, y)) for y in range(0, height, 6) for x in range(0, width, 6)]
    counts = {}
    for pixel in pixels:
        name = nearest(pixel)
        if name is not None:
            counts[name] = counts.get(name, 0) + 1
    parts = ["%s %.1f%%" % (name, 100.0 * counts[name] / len(pixels)) for name in COLOURS if counts.get(name)]
    print("%s: %dx%d, %d colours; %s" % (path.split("/")[-1], width, height, len(set(pixels)),
                                         ", ".join(parts) or "none of the app's colours"))
    return 100.0 * sum(counts.get(name, 0) for name in ROOM) / len(pixels)


if __name__ == "__main__":
    args = sys.argv[1:]
    need = 0.0
    if args[:1] == ["--need-room"]:
        need = float(args[1])
        args = args[2:]
    enough = True
    for arg in args:
        try:
            enough = main(arg) >= need and enough
        except Exception as problem:  # a missing or damaged picture must not stop the test
            print("%s: could not be read (%s)" % (arg, problem))
            enough = enough and need <= 0.0
    sys.exit(0 if enough else 1)
