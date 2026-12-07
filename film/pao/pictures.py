"""The pictures pinned up in the loft: drawn here, by code, and kept as .png files.

    pictures.made("earth")      the path of the picture, drawn now if it is not there yet

NAMES says which there are, and what each shows.
"""
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / ".build" / "pao" / "pictures"

NAMES = {
    "earth": "the Earth, blue and green, as a child would draw it",
    "bamboo": "bamboo growing, green, under a sun",
    "panda_helmet": "a panda with a round helmet on its head",
    "pod": "the escape pod, with an arrow from the Moon to the Earth",
    "seed": "a seed in a jar, and the bamboo it will be",
    "keepers": "the dome's last keepers, side by side",
}


def made(name, wide=600, high=450):
    """The path of a picture, by its name. This is a stand-in: a sheet of paper with the
    name on it, until the pictures are drawn."""
    from PIL import Image, ImageDraw
    if name not in NAMES:
        raise KeyError("there is no picture called %s: see NAMES" % name)
    BUILD.mkdir(parents=True, exist_ok=True)
    path = BUILD / ("%s.png" % name)
    if not path.exists():
        paper = Image.new("RGB", (wide, high), (224, 214, 190))
        ImageDraw.Draw(paper).text((20, 20), name, fill=(60, 50, 40))
        paper.save(path)
    return path
