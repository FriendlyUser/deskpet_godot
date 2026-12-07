"""The cut: frames and sound, joined into the film.

    join(film, "final")        .build/<film>/<film>.mp4, as it goes to YouTube
    join(film, "rough")        .build/<film>/<film>_rough.mp4, from whatever frames there are
    thumbnail(film)            .build/<film>/thumbnail.png, 1280 x 720

A film's film.py may say more about its cut:

    TITLES = [dict(text="PAO", at=44.0, lasts=5.0, size=0.16, spaced=0.5, y=0.44), ...]
        words over the picture: when (seconds into the film), for how long, how big (of the
        picture's height), how far apart the letters are (of a letter's size), where (0 top,
        1 bottom; x likewise, 0.5 the middle), and if wanted colour=, fade= (seconds, or a
        pair: in and out, 0 for none, so a title can hold to the film's last frame) and
        font= (a typeface's file name, such as "InterDisplay-Thin.otf", used if this
        computer has it)
    FADES = (1.0, 1.5)                  the picture comes up from black, and goes back to it
    GRAIN = 4                           film grain, 0 for none (ffmpeg's noise filter)
    VIGNETTE = 0.35                     the corners darkened, 0 for none
    THUMBNAIL = dict(shot="earth", t=2.0, text="PAO", ...)

A frame that is missing is stood in for by the last one before it, so a film can be watched
while it is still being rendered. ffmpeg does the work, and has to be installed.
"""
import json
import shutil
import subprocess
from pathlib import Path

from .film import FPS
from .shoot import folder_of, sized

FONTS = ("Inter-Light.otf", "Inter-Regular.otf", "Inter.ttc", "HelveticaNeue.ttc", "Helvetica.ttc", "SegoeUI-Light.ttf", "segoeuil.ttf",
         "LiberationSans-Regular.ttf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf")


def _font(size, names=FONTS):
    """Letters of a size, in the first of some typefaces that this computer has."""
    from PIL import ImageFont
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    for folder in ("/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"), "/Library/Fonts", "/System/Library/Fonts", "C:/Windows/Fonts"):
        for name in names:
            found = list(Path(folder).rglob(name)) if Path(folder).is_dir() else []
            if found:
                return ImageFont.truetype(str(found[0]), size)
    return ImageFont.load_default(size)


def words(text, size, spaced=0.0, colour=(255, 255, 255), names=FONTS):
    """Some words as a picture on nothing (a clear background), the letters `spaced` apart
    by that much of their size."""
    from PIL import Image, ImageDraw
    font = _font(int(size), names)
    gap = spaced * size
    widths = [font.getlength(ch) for ch in text]
    wide = int(sum(widths) + gap * (len(text) - 1)) + 8
    up, down = font.getmetrics()
    out = Image.new("RGBA", (max(wide, 1), up + down + 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(out)
    x = 4.0
    for ch, w in zip(text, widths):
        draw.text((x, 4), ch, font=font, fill=tuple(colour) + (255,))
        x += w + gap
    return out


def _card(title, size):
    """A title of TITLES as a picture the size of the film, clear but for the words."""
    from PIL import Image
    wide, high = size
    card = Image.new("RGBA", (wide, high), (0, 0, 0, 0))
    lines = title["text"].split("\n")
    names = (title["font"],) + FONTS if title.get("font") else FONTS
    made = [words(line, title.get("size", 0.08) * high, title.get("spaced", 0.0), tuple(title.get("colour", (255, 255, 255))), names) for line in lines]
    total = sum(m.size[1] for m in made)
    y = int(title.get("y", 0.5) * high - total / 2)
    for m in made:
        card.alpha_composite(m, (int(title.get("x", 0.5) * wide - m.size[0] / 2), y))
        y += m.size[1]
    return card


def _title_filter(n, title):
    """ffmpeg's filter for the nth title: its card faded in, held, faded out, and moved to
    the moment it is shown. `fade` is seconds for both ends, or a pair (in, out)."""
    fade = title.get("fade", 1.0)
    fade_in, fade_out = fade if isinstance(fade, (tuple, list)) else (fade, fade)
    steps = ["format=rgba"]
    if fade_in:
        steps.append("fade=in:st=0:d=%.3f:alpha=1" % fade_in)
    if fade_out:
        steps.append("fade=out:st=%.3f:d=%.3f:alpha=1" % (title["lasts"] - fade_out, fade_out))
    steps.append("setpts=PTS+%.3f/TB" % title["at"])
    return "[%d:v]%s[t%d]" % (n + 1, ",".join(steps), n)


def frames_of(film, look, say=print):
    """The picture for every frame of the film, in order: its own if it has been rendered,
    or else the last one before it. And how many were missing."""
    out, missing, last = [], 0, None
    for shot in film.shots:
        folder = folder_of(film, shot, look)
        for i in range(shot.frames):
            path = folder / ("%04d.png" % i)
            if path.exists():
                last = path
            else:
                missing += 1
                if last is None:                               # nothing before it: the next one there is
                    later = sorted(folder.glob("[0-9]*.png"))
                    last = later[0] if later else None
            out.append(last)
    if any(p is None for p in out):
        first = next((p for p in out if p is not None), None)
        if first is None:
            raise FileNotFoundError("no frame of %s has been rendered as %s" % (film.name, look))
        out = [p or first for p in out]
    return out, missing


def _run(args, say=print):
    done = subprocess.run(args, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError("ffmpeg failed:\n" + " ".join(str(a) for a in args) + "\n" + done.stderr[-3000:])
    return done


def loudness(wav):
    """How loud a sound file is as YouTube measures it, from ffmpeg: a dictionary with
    input_i (LUFS over the whole of it), input_tp (its highest peak) and more."""
    done = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    text = done.stderr[done.stderr.rindex("{"):done.stderr.rindex("}") + 1]
    return json.loads(text)


def join(film, look="final", out=None, sound=None, say=print):
    """Joins the frames of a look and the film's sound into an .mp4: H.264 and AAC, as
    YouTube asks for them. Gives the file's path."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg was not found: install it to join the film")
    m = film.module
    build = film.build
    build.mkdir(parents=True, exist_ok=True)
    out = Path(out) if out else build / ("%s%s.mp4" % (film.name, "" if look == "final" else "_" + look))
    paths, missing = frames_of(film, look)
    if missing:
        say("  %d of %d frames are not rendered yet: each is stood in for by the one before" % (missing, len(paths)))
    listing = build / ("frames_%s.txt" % look)
    with open(listing, "w") as file:
        file.write("ffconcat version 1.0\n")
        for path in paths:
            file.write("file '%s'\nduration %.8f\n" % (path, 1 / FPS))
        file.write("file '%s'\n" % paths[-1])
    wide, high = film.size if look == "final" else sized(film, look)["size"]       # the film is its own size, whatever size its frames were rendered at
    seconds = film.frames / FPS
    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-r", str(FPS), "-i", str(listing)]
    chain = ["[0:v]fps=%d,scale=%d:%d:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" % (FPS, wide, high)]
    if getattr(m, "VIGNETTE", 0):
        chain[0] += ",vignette=angle=%.3f" % m.VIGNETTE
    if getattr(m, "GRAIN", 0):
        chain[0] += ",noise=alls=%d:allf=t" % m.GRAIN
    last = "v0"
    chain[0] += "[v0]"
    for n, title in enumerate(getattr(m, "TITLES", ())):
        card = build / ("title_%d.png" % n)
        _card(title, (wide, high)).save(card)
        args += ["-loop", "1", "-framerate", str(FPS), "-t", "%.3f" % title["lasts"], "-i", str(card)]
        chain.append(_title_filter(n, title))
        chain.append("[%s][t%d]overlay=eof_action=pass[v%d]" % (last, n, n + 1))
        last = "v%d" % (n + 1)
    fades = getattr(m, "FADES", (0.0, 0.0))
    end = "null"
    if fades[0]:
        end = "fade=in:st=0:d=%.3f" % fades[0]
    if fades[1]:
        end += ("," if end != "null" else "") + "fade=out:st=%.3f:d=%.3f" % (seconds - fades[1], fades[1])
        end = end.replace("null,", "")
    chain.append("[%s]%s[v]" % (last, end))
    sound = Path(sound) if sound else build / "sound.wav"
    if sound.exists():
        heard = loudness(sound)
        args += ["-i", str(sound)]
        chain.append("[%d:a]loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true,aresample=48000[a]"
                     % (len(getattr(m, "TITLES", ())) + 1, heard["input_i"], heard["input_tp"], heard["input_lra"], heard["input_thresh"], heard["target_offset"]))
    else:
        say("  no sound yet (%s): the film is joined silent" % sound)
    args += ["-filter_complex", ";".join(chain), "-map", "[v]"]
    if sound.exists():
        args += ["-map", "[a]", "-c:a", "aac", "-b:a", "384k", "-ar", "48000"]
    final = look == "final"
    args += ["-c:v", "libx264", "-preset", "slow" if final else "veryfast", "-crf", "15" if final else "22", "-profile:v", "high", "-bf", "2", "-g", str(FPS // 2),
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
             "-movflags", "+faststart", "-t", "%.3f" % seconds, str(out)]
    _run(args)
    say("  %s: %.1f s, %d x %d, %.1f MB" % (out, seconds, wide, high, out.stat().st_size / 1e6))
    return out


def thumbnail(film, look="final", out=None, say=print):
    """The picture YouTube shows for the film: one of its frames (THUMBNAIL names the shot
    and the moment), 1280 x 720, with the words over it if any are given."""
    from PIL import Image
    how = dict(getattr(film.module, "THUMBNAIL", {}))
    shot = film.shot(how["shot"]) if "shot" in how else film.shots[len(film.shots) // 2]
    i = min(shot.frames - 1, int(round(how.get("t", shot.seconds / 2) * FPS)))
    path = folder_of(film, shot, look) / ("%04d.png" % i)
    if not path.exists():
        raise FileNotFoundError("the thumbnail's frame is not rendered: %s" % path)
    wide, high = 1280, 720
    frame = Image.open(path).convert("RGB")
    scale = max(wide / frame.size[0], high / frame.size[1])
    frame = frame.resize((round(frame.size[0] * scale), round(frame.size[1] * scale)), Image.LANCZOS)
    left, top = (frame.size[0] - wide) // 2, (frame.size[1] - high) // 2
    frame = frame.crop((left, top, left + wide, top + high)).convert("RGBA")
    for title in how.get("titles", ()):
        frame.alpha_composite(_card(title, (wide, high)))
    out = Path(out) if out else film.build / "thumbnail.png"
    frame.convert("RGB").save(out)
    say("  %s" % out)
    return out
