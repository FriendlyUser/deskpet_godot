#!/usr/bin/env python3
"""Chooses which characters a build of Buddy Studio Desktop ships with.

    python3 tools/choose_characters.py kori sprig     # ship Kori and Sprig only
    python3 tools/choose_characters.py --all          # ship every character again
    python3 tools/choose_characters.py --list         # say which characters are shipped now

Every character in res://characters goes into every build unless it is left out here. The
script writes the characters it leaves out into the "exclude_filter" of every export preset
in export_presets.cfg (the same box as Project > Export > Resources > "Filters to exclude
files"), so exports from the Godot editor, from the command line and from the automatic
build all leave them out. Nothing is deleted: --all puts them back.

Always shipped, whatever is chosen:
  - remix, the character drawn in code that every other one falls back to;
  - _templates, the starting points Buddy Studio's "New buddy..." copies.

If the character a new mate starts as ("default_character" in config/buddy_config.json) is
left out, the first character chosen takes its place there.

A character left out of a build can still be added to it later: every character folder,
zipped, can be dropped on a mate (or put in the inbox, or given to --add-character). The
automatic build makes those zips; see "Character packs" in docs/CUSTOMIZING.md.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHARACTERS = ROOT / "characters"
PRESETS = ROOT / "export_presets.cfg"
CONFIG = ROOT / "config" / "buddy_config.json"
ALWAYS = {"remix"}
FILTER = re.compile(r'^exclude_filter="(.*)"$', re.M)
LEFT_OUT = re.compile(r"^characters/([^/*]+)/\*$")


def available():
    """Every character folder in the project (not _templates, not hidden ones)."""
    return sorted(p.name for p in CHARACTERS.iterdir() if p.is_dir() and not p.name.startswith(("_", ".")))


def left_out_now(text):
    """The characters the presets leave out at the moment (those of the first preset)."""
    found = FILTER.search(text)
    if not found:
        return []
    return [m.group(1) for part in found.group(1).split(",") if (m := LEFT_OUT.match(part.strip()))]


def with_left_out(text, leave_out):
    """export_presets.cfg with every preset's exclude_filter leaving out exactly these
    characters, and everything else it had kept as it was."""
    def rewrite(found):
        parts = [p.strip() for p in found.group(1).split(",") if p.strip()]
        kept = [p for p in parts if not LEFT_OUT.match(p)]
        return 'exclude_filter="%s"' % ", ".join(kept + [f"characters/{name}/*" for name in leave_out])
    return FILTER.sub(rewrite, text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help="the characters to ship (their folder names)")
    parser.add_argument("--all", action="store_true", help="ship every character")
    parser.add_argument("--list", action="store_true", help="say which characters are shipped, and change nothing")
    args = parser.parse_args()

    every = available()
    text = PRESETS.read_text(encoding="utf-8")
    if args.list or (not args.names and not args.all):
        out = set(left_out_now(text))
        for name in every:
            print(f"  {'shipped    ' if name not in out else 'left out   '}{name}{'  (always)' if name in ALWAYS else ''}")
        if not args.list:
            print("\nName the characters to ship, or give --all. See --help.")
        return

    if args.all:
        chosen = every
    else:
        chosen = []
        for raw in args.names:
            for name in raw.replace(",", " ").split():
                if name not in every:
                    sys.exit(f"There is no character '{name}' in {CHARACTERS}. There are: {', '.join(every)}")
                if name not in chosen:
                    chosen.append(name)
    leave_out = [name for name in every if name not in chosen and name not in ALWAYS]
    PRESETS.write_text(with_left_out(text, leave_out), encoding="utf-8")

    # The character a new mate starts as must be one that is shipped.
    config = CONFIG.read_text(encoding="utf-8")
    default = re.search(r'^(\s*"default_character"\s*:\s*")([^"]*)(")', config, re.M)
    shipped = [name for name in every if name not in leave_out]
    if default and default.group(2) not in shipped:
        first = next((name for name in chosen if name not in ALWAYS), "remix")
        CONFIG.write_text(config[:default.start(2)] + first + config[default.end(2):], encoding="utf-8")
        print(f"A new mate now starts as '{first}' ('{default.group(2)}' is left out).")

    print("Shipped: " + ", ".join(shipped))
    print("Left out: " + (", ".join(leave_out) if leave_out else "none"))


if __name__ == "__main__":
    main()
