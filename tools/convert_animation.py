#!/usr/bin/env python3
"""Turns an animated GIF, animated WebP or animated PNG into a sprite sheet Buddy Studio Desktop can use.

Godot cannot read animated GIF or WebP files, so each animation of a character is a
"sprite sheet": one PNG holding every frame in a grid, read left to right, top to bottom.
This script makes one, and works out how long each frame is shown.

    pip install pillow
    python3 convert_animation.py walk.gif
    python3 convert_animation.py dance_spin.webp --columns 8
    python3 convert_animation.py my-character/ --update
    python3 convert_animation.py res://-folder/ --update --format webp --import-files --remove-originals

The first form writes walk_10x2.png (say) next to walk.gif and prints the lines to put in
character.json. Give a folder instead of a file to convert every GIF and WebP in it, and add
--update to write the timings into that folder's character.json for you. The original files
are left alone unless --remove-originals is given; the app cannot read them, so take them out
once you are happy.

Frames that are shown for the same time are fine as they are, so a clip whose frames all
last equally long just gets an "fps" (frames per second) instead of a list of timings.

--format webp saves the sheets as (single, not animated) WebP pictures instead of PNGs:
much smaller for soft, painted art, very slightly lossy in colour and exact in transparency.
--import-files writes the small .import file Godot needs next to every picture of a
character that is to ship inside the project (in res://characters).

A character from the DeskDancer desktop app is brought over like this (its character.json,
with each clip's anchor and menu name, works as it is):

    cp -r ../deskdancer/characters/<name> characters/<name> && rm -rf characters/<name>/_source
    python3 tools/convert_animation.py characters/<name> --update --format webp --import-files --remove-originals
"""
import argparse
import json
import struct
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("This needs Pillow. Install it with:  pip install pillow")

ANIMATED = {".gif", ".webp", ".png", ".apng"}


def webp_durations(path):
    """How long each frame of an animated WebP is shown, in milliseconds, read from the file
    itself. (Pillow does not report it for WebP, and guessing would change the animation's
    speed: a dance would no longer keep to the beat.)"""
    data = path.read_bytes()
    durations = []
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return durations
    pos = 12
    while pos + 8 <= len(data):
        tag, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        if tag == b"ANMF" and size >= 16:
            durations.append(int.from_bytes(data[pos + 20:pos + 23], "little"))
        pos += 8 + size + (size & 1)
    return durations


def read_frames(path):
    """Every frame of an animation as an RGBA picture, and how many milliseconds each one
    is shown for."""
    image = Image.open(path)
    count = getattr(image, "n_frames", 1)
    from_file = webp_durations(path) if path.suffix.lower() == ".webp" else []
    frames, durations = [], []
    for index in range(count):
        image.seek(index)
        image.load()
        frames.append(image.convert("RGBA"))
        ms = from_file[index] if len(from_file) == count else image.info.get("duration") or 100
        # Browsers treat a GIF frame time of 0 or 10 ms as 100 ms, and so does Buddy Studio Desktop.
        durations.append(100 if ms <= 10 else int(ms))
    return frames, durations


# The longest side a sheet may have: what WebP allows, and well inside what Godot reads.
MAX_SIDE = 16383


def make_sheet(frames, columns):
    """Lays the frames out in a grid. Every frame gets a cell the size of the largest one.
    A grid that the frames fill completely is preferred (the largest number of columns, up to
    the one asked for, that they divide into exactly); when that would make a long thin strip
    (58 frames only divide into 2 columns), the last row is left part empty instead. The
    entry for character.json always says how many frames there are."""
    width = max(f.width for f in frames)
    height = max(f.height for f in frames)
    asked = max(1, min(columns, len(frames)))
    columns = asked
    while len(frames) % columns:
        columns -= 1
    if columns * 2 < asked:
        columns = asked
    rows = -(-len(frames) // columns)
    if columns * width > MAX_SIDE or rows * height > MAX_SIDE:
        sys.exit(f"The sheet would be {columns * width} x {rows * height} pixels, more than {MAX_SIDE} on a side. "
                 "Try another --columns, or make the frames smaller.")
    sheet = Image.new("RGBA", (columns * width, rows * height), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % columns) * width, (i // columns) * height))
    return sheet, columns, rows


def convert(path, columns, form="png"):
    """Converts one file. Returns (clip key, entry for character.json), or None if the file
    has only one frame and needs no converting."""
    frames, durations = read_frames(path)
    if len(frames) < 2:
        print(f"{path.name}: only one picture, nothing to convert")
        return None
    sheet, columns, rows = make_sheet(frames, columns)
    out = path.with_name(f"{path.stem}_{columns}x{rows}.{form}")
    if form == "webp":
        sheet.save(out, lossless=False, quality=90, alpha_quality=100, method=6, exact=False)
    else:
        sheet.save(out, optimize=True)
    print(f"{path.name}: {len(frames)} frames, {sum(durations) / 1000:.2f} s -> {out.name} "
          f"({sheet.width}x{sheet.height} pixels, {out.stat().st_size // 1024} KB)")

    entry = {"file": out.name, "columns": columns, "rows": rows, "count": len(frames)}
    if len(set(durations)) == 1:
        entry["fps"] = round(1000 / durations[0], 3)
    else:
        entry["durations"] = durations
    return path.stem.lower().replace(" ", "_").replace("-", "_"), entry


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", type=Path, help="an animated GIF, WebP or PNG, or a character folder")
    parser.add_argument("--columns", type=int, default=10, help="frames across the sheet (default 10)")
    parser.add_argument("--update", action="store_true", help="write the timings into the folder's character.json")
    parser.add_argument("--format", choices=("png", "webp"), default="png", help="what the sheets are saved as (default png)")
    parser.add_argument("--import-files", action="store_true",
                        help="write the .import file Godot needs next to every picture (for characters shipped in res://)")
    parser.add_argument("--remove-originals", action="store_true", help="delete the animated files once they are converted")
    args = parser.parse_args()

    if args.path.is_dir():
        files = sorted(p for p in args.path.iterdir() if p.suffix.lower() in ANIMATED)
        folder = args.path
    elif args.path.is_file():
        files = [args.path]
        folder = args.path.parent
    else:
        sys.exit(f"Not found: {args.path}")

    clips, converted = {}, []
    for path in files:
        if path.suffix.lower() == ".png" and getattr(Image.open(path), "n_frames", 1) < 2:
            continue  # an ordinary picture
        result = convert(path, args.columns, args.format)
        if result:
            clips[result[0]] = result[1]
            converted.append(path)
    if args.import_files:
        write_import_files(folder)
    if not clips:
        print("Nothing needed converting.")
        return

    manifest_path = folder / "character.json"
    if args.update:
        manifest = {}
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                sys.exit(f"{manifest_path} has comments or a mistake in it, so it was left alone. "
                         "Copy the lines below into it by hand.\n" + json.dumps({"clips": clips}, indent=2))
        existing = manifest.setdefault("clips", {})
        for key, entry in clips.items():
            # Keep what the user set by hand (a menu name, an anchor), and replace the rest.
            kept = {k: v for k, v in existing.get(key, {}).items() if k in ("name", "anchor", "scale", "loop")} \
                if isinstance(existing.get(key), dict) else {}
            existing[key] = {**entry, **kept}
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Updated {manifest_path}")
    else:
        print("\nPut these lines inside \"clips\" in character.json:\n")
        print(json.dumps(clips, indent=2)[1:-1].strip("\n"))
    if args.remove_originals:
        for path in converted:
            path.unlink()
            (path.parent / (path.name + ".import")).unlink(missing_ok=True)
        print(f"Removed the {len(converted)} animated files that were converted.")
    else:
        print("\nThe original files were left as they were. Move them out of the character folder "
              "(or delete them) once you are happy, or the app will say it cannot read them.")


def write_import_files(folder):
    """Tells Godot to keep each picture as it is ("Keep File") instead of making a texture of
    it: the app reads the pictures itself, and a kept file is still there in an exported game."""
    for picture in sorted(folder.rglob("*")):
        if picture.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg") and "/_" not in picture.as_posix()[len(folder.as_posix()):]:
            (picture.parent / (picture.name + ".import")).write_text('[remap]\n\nimporter="keep"\n')


if __name__ == "__main__":
    main()
