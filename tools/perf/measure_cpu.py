#!/usr/bin/env python3
"""How much CPU the desktop mates use, on Windows, Linux and macOS.

Starts Godot on the project once per scenario (one mate standing about, three mates, a mate
dancing, a mate asleep...), each time with a user-data folder of its own (APPDATA and
LOCALAPPDATA on Windows, XDG_DATA_HOME and XDG_CONFIG_HOME on Linux, HOME on macOS), so the
settings saved on this computer are never read or changed. It waits for the app to settle,
reads how much processor time the app's processes used over the next seconds, and prints a
table: the CPU used as a percentage of ONE core (100% = one core kept busy) and of the whole
machine (100% = every core busy). Task Manager on Windows shows the second kind; top on Linux
shows the first.

    python3 tools/perf/measure_cpu.py                       # every scenario, 20 s each
    python3 tools/perf/measure_cpu.py --list                # what the scenarios are
    python3 tools/perf/measure_cpu.py kori-still kori-dance --seconds 30 --repeat 3
    python3 tools/perf/measure_cpu.py --godot "C:/Godot/Godot_v4.7.2-stable_win64.exe"
    python3 tools/perf/measure_cpu.py --custom -- --character remix --inside
    python3 tools/perf/measure_cpu.py --game build/linux/BuddyStudioDesktop.x86_64 --screenshots --logs logs
    python3 tools/perf/measure_cpu.py --headless             # the app's own work alone, nothing drawn

Needs Python 3.8 or newer and psutil (python3 -m pip install psutil). Godot comes from
--godot, else the GODOT environment variable, else "godot" on the PATH. On Linux without a
screen (a CI runner, a container) it starts its own virtual screen with Xvfb.

What is measured:
- Normally the project, run by the Godot editor program. --game measures an exported build
  instead (BuddyStudioDesktop.exe, BuddyStudioDesktop.x86_64...): that is what users run, and
  its scripts run faster than in the editor program, which also checks them as they go.
- --headless runs without a screen (Godot's --headless): nothing is drawn, so what is left is
  the app's own work (its scripts and Godot's main loop), whatever graphics the computer has.
- --screenshots takes a screenshot of the desktop before each run starts and another at its
  end (both kept in --logs), and looks for the mates in what changed between the two: a
  picture with many colours in it, not an empty or black window. A run whose mates cannot be
  seen fails, but only when the screenshots themselves worked. Needs Pillow
  (python3 -m pip install pillow); on Linux it reads the X screen.

Exit code: 0 when every scenario ran; 1 when the app crashed (stopped by itself) in one, one
used more than --max-percent of one core (when that is given), or its mates could not be seen
(with --screenshots); 2 for a mistake in the options.
A computer with no graphics card (most CI runners) draws in software, which costs far more CPU
than a real graphics card does, so treat CI numbers as an upper bound, not as what users see.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import psutil
except ImportError:  # pragma: no cover - said plainly instead of a traceback
    sys.exit("measure_cpu.py needs psutil: python3 -m pip install psutil")

PROJECT = Path(__file__).resolve().parents[2]

# Settings that keep a mate from walking off or dancing on its own, so a scenario measures one
# thing. (Any setting the app saves in settings.json can go in a scenario; see app/app_settings.gd.)
STILL = {"wander": False, "auto_dance": False}

# name -> (what it is, settings.json for it, options for the app)
SCENARIOS: dict[str, tuple[str, dict, list[str]]] = {
    "kori-still": ("Kori (pictures) standing about", {**STILL, "mates": [{"character": "kori"}]}, []),
    "lark-still": ("Lark (a big picture pack) standing about", {**STILL, "mates": [{"character": "lark"}]}, []),
    "remix-still": ("Remix (drawn in code) standing about", {**STILL, "mates": [{"character": "remix"}]}, []),
    "three-still": ("Kori, Lark and Rowan standing about",
                    {**STILL, "mates": [{"character": "kori"}, {"character": "lark"}, {"character": "rowan"}]}, []),
    "kori-dance": ("Kori dancing (the dance party)", {**STILL, "mates": [{"character": "kori"}]}, ["--dance"]),
    "remix-dance": ("Remix (drawn in code) dancing", {**STILL, "mates": [{"character": "remix"}]}, ["--dance"]),
    "kori-nap": ("Kori asleep", {**STILL, "mates": [{"character": "kori"}]}, ["--nap"]),
    "kori-seek": ("Kori hiding in hide and seek (waiting to be found)", {**STILL, "mates": [{"character": "kori"}]},
                  ["--hide-and-seek"]),
    "three-race": ("Kori, Remix and Ember racing round the track (the race window open)",
                   {**STILL, "mates": [{"character": "kori"}, {"character": "remix"}, {"character": "ember"}]}, ["--race"]),
    "two-seek": ("Kori and Remix playing hide and seek together",
                 {**STILL, "mates": [{"character": "kori"}, {"character": "remix"}]}, ["--hide-and-seek"]),
    # (With --fish the first bite takes a minute, so these measure a buddy waiting for a bite.)
    "kori-fish": ("Kori fishing, waiting for a bite", {**STILL, "mates": [{"character": "kori"}]}, ["--fish"]),
    "remix-fish": ("Remix (drawn in code) fishing, waiting for a bite", {**STILL, "mates": [{"character": "remix"}]},
                   ["--fish"]),
    "kori-fish-soon": ("Kori fishing with bites ten times as soon (reeling in, catches landing)",
                       {**STILL, "mates": [{"character": "kori"}]}, ["--fish-soon"]),
    "kori-lively": ("Kori as installed (walks and dances on its own)", {"mates": [{"character": "kori"}]}, []),
    # (A timer's chip changes once a second: this should cost no more than kori-still.)
    "kori-timer": ("Kori standing about with a 25-minute timer counting down", {**STILL, "mates": [{"character": "kori"}]},
                   ["--timer", "25"]),
    "remix-timer": ("Remix (drawn in code) standing about with a 25-minute timer counting down",
                    {**STILL, "mates": [{"character": "remix"}]}, ["--timer", "25"]),
    # (A hat and a colour variant: to compare with kori-still, remix-still and kori-dance.)
    "kori-dressed": ("Kori standing about in a top hat, in mint (drawn through the colour shader)",
                     {**STILL, "mates": [{"character": "kori", "hat": "top_hat", "colour": "mint"}]}, []),
    "remix-dressed": ("Remix (drawn in code) standing about in a party hat, in gold",
                      {**STILL, "mates": [{"character": "remix", "hat": "party", "colour": "gold"}]}, []),
    "kori-dressed-dance": ("Kori dancing in a crown, in rose",
                           {**STILL, "mates": [{"character": "kori", "hat": "crown", "colour": "rose"}]}, ["--dance"]),
}
DEFAULT_SCENARIOS = ["kori-still", "lark-still", "remix-still", "three-still", "kori-dance", "kori-nap", "kori-fish"]


def user_dir_name(project: Path) -> str:
    """The folder Godot keeps this project's user:// in, from project.godot."""
    text = (project / "project.godot").read_text(encoding="utf-8")
    custom = re.search(r'^config/custom_user_dir_name="(.*)"', text, re.M)
    if custom and re.search(r"^config/use_custom_user_dir=true", text, re.M):
        return custom.group(1)
    name = re.search(r'^config/name="(.*)"', text, re.M)
    return str(Path("godot") / "app_userdata" / (name.group(1) if name else "Unnamed"))


def isolated_env(data: Path) -> tuple[dict, Path]:
    """Environment variables that give Godot its own user-data folder under [data], and where
    the project's user:// then is."""
    env = dict(os.environ)
    system = platform.system()
    if system == "Windows":
        env["APPDATA"] = str(data / "Roaming")
        env["LOCALAPPDATA"] = str(data / "Local")
        root = data / "Roaming"
    elif system == "Darwin":
        env["HOME"] = str(data)
        root = data / "Library" / "Application Support"
    else:
        env["XDG_DATA_HOME"] = str(data / "share")
        env["XDG_CONFIG_HOME"] = str(data / "config")
        env["XDG_CACHE_HOME"] = str(data / "cache")
        root = data / "share"
    return env, root


class VirtualScreen:
    """An Xvfb screen of its own, for Linux machines without one."""

    def __init__(self, size: str) -> None:
        self.proc = None
        self.display = ""
        self.size = size

    def __enter__(self) -> "VirtualScreen":
        read_fd, write_fd = os.pipe()
        self.proc = subprocess.Popen(
            ["Xvfb", "-displayfd", str(write_fd), "-screen", "0", self.size + "x24", "-nolisten", "tcp"],
            pass_fds=(write_fd,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(write_fd)
        with os.fdopen(read_fd) as pipe:
            number = pipe.readline().strip()
        if not number:
            raise RuntimeError("Xvfb did not start")
        self.display = ":" + number
        return self

    def __exit__(self, *_exc) -> None:
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def process_tree_cpu(root: psutil.Process) -> dict[int, float]:
    """Seconds of CPU each process in [root]'s tree has used so far, by process id. (On Windows
    Godot's "console" program starts the real one as a child, so the whole tree is counted.)"""
    used: dict[int, float] = {}
    try:
        procs = [root] + root.children(recursive=True)
    except psutil.NoSuchProcess:
        return used
    for proc in procs:
        try:
            times = proc.cpu_times()
            used[proc.pid] = times.user + times.system
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return used


def stop(proc: subprocess.Popen) -> None:
    """Closes the app and anything it started."""
    try:
        children = psutil.Process(proc.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        children = []
    for each in [proc] + children:
        try:
            each.terminate()
        except (psutil.NoSuchProcess, ProcessLookupError):
            pass
    try:
        proc.wait(8)
    except subprocess.TimeoutExpired:
        proc.kill()
    for child in children:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass


def grab_screen(display: str):
    """A screenshot of the whole desktop (an RGB Pillow image) and "", or None and why one could
    not be taken. [display] is the X screen on Linux ("" for the one in DISPLAY)."""
    try:
        from PIL import ImageGrab
    except ImportError:
        return None, "Pillow is not installed (python3 -m pip install pillow)"
    try:
        system = platform.system()
        if system == "Windows":
            image = ImageGrab.grab(all_screens=True)
        elif system == "Darwin":
            image = ImageGrab.grab()
        else:
            image = ImageGrab.grab(xdisplay=display or os.environ.get("DISPLAY", ""))
    except Exception as problem:  # (Pillow raises OSError, ValueError... depending on the system)
        return None, f"no screenshot: {problem}"
    return image.convert("RGB"), ""


# How the screenshots are compared: the screen is looked at in squares of CELL pixels; a square
# changed where at least CELL_SHARE of its pixels did; a group of changed squares is a mate when
# it is at least MATE_CELLS squares and its changed pixels have at least MATE_COLOURS colours
# (a picture is shaded and has soft edges; a window that shows nothing is one flat colour).
CELL = 16
CELL_SHARE = 0.03
MATE_CELLS = 4
MATE_COLOURS = 24


def pictures_between(before, after) -> tuple[int, int]:
    """How many separate pictures appeared on the screen between the screenshots [before] and
    [after], and how many pixels changed in all."""
    from PIL import Image, ImageChops
    if before.size != after.size:
        return 0, 0
    changed = ImageChops.difference(before, after).convert("L").point(lambda v: 255 if v > 12 else 0)
    total = changed.histogram()[255]
    if total == 0:
        return 0, 0
    width, height = after.size
    cols, rows = math.ceil(width / CELL), math.ceil(height / CELL)
    # Each square's share of changed pixels (a box filter averages the 0/255 mask).
    shares = changed.resize((cols, rows), Image.BOX)
    hot = {(x, y) for y in range(rows) for x in range(cols) if shares.getpixel((x, y)) >= 255 * CELL_SHARE}
    seen = 0
    while hot:
        # One group of touching squares (diagonals count).
        group, todo = set(), [hot.pop()]
        while todo:
            x, y = todo.pop()
            group.add((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    other = (x + dx, y + dy)
                    if other in hot:
                        hot.remove(other)
                        todo.append(other)
        if len(group) < MATE_CELLS:
            continue
        x0 = min(x for x, _ in group) * CELL
        y0 = min(y for _, y in group) * CELL
        x1 = min(width, (max(x for x, _ in group) + 1) * CELL)
        y1 = min(height, (max(y for _, y in group) + 1) * CELL)
        # The colours of the changed pixels only (the rest painted one colour, left out).
        filler = (255, 0, 255)
        shown = Image.composite(after.crop((x0, y0, x1, y1)), Image.new("RGB", (x1 - x0, y1 - y0), filler),
                                changed.crop((x0, y0, x1, y1)))
        colours = shown.getcolors((x1 - x0) * (y1 - y0)) or []
        if len([c for _count, c in colours if c != filler]) >= MATE_COLOURS:
            seen += 1
    return seen, total


def run_one(args: argparse.Namespace, name: str, settings: dict | None, app_args: list[str],
            display: str, run: int) -> dict:
    """Runs one scenario once and returns what was measured."""
    data = Path(tempfile.mkdtemp(prefix="buddy-cpu-"))
    env, root = isolated_env(data)
    user = root / user_dir_name(args.project)
    user.mkdir(parents=True, exist_ok=True)
    if settings is not None:
        (user / "settings.json").write_text(json.dumps(settings, indent="\t"), encoding="utf-8")
    if display:
        env["DISPLAY"] = display
    file_log = data / "godot-file.log"
    if args.game:
        # An exported build carries the project inside it. (Its own log file as well: a Windows
        # build that is not a console program may not write to the output it was given.)
        command = [str(args.game), "--log-file", str(file_log)]
    else:
        command = [args.godot, "--path", str(args.project)]
    if args.headless:
        command += ["--headless"]
    elif args.driver:
        command += ["--rendering-driver", args.driver]
    command += args.godot_arg + ["--"] + app_args
    log_path = (args.logs / f"{name}-{run}.log") if args.logs else data / "godot.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    result = {"scenario": name, "run": run, "crashed": False, "exit_code": None, "one_core": None,
              "machine": None, "peak_one_core": None, "script_errors": 0, "log": str(log_path),
              "mates": len(settings["mates"]) if settings and "mates" in settings else None,
              "seen": None, "screenshot": ""}
    before = after = None
    if args.screenshots:
        before, result["screenshot"] = grab_screen(display)
        if before is not None and not args.own_screen and all(low == high for low, high in before.getextrema()):
            # A desktop is never one flat colour (a taskbar, a wallpaper...): the system did not
            # let the screenshot see it. (The virtual screen this script starts is blank, though.)
            before, result["screenshot"] = None, "the screenshot came out blank (one colour), so it shows nothing"
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(command, cwd=args.game.parent if args.game else args.project, env=env,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            root_proc = psutil.Process(proc.pid)
            deadline = time.monotonic() + args.warmup
            while time.monotonic() < deadline and proc.poll() is None:
                time.sleep(0.2)
            if proc.poll() is None:
                start = process_tree_cpu(root_proc)
                t0 = time.monotonic()
                last, last_t, peak = dict(start), t0, 0.0
                end_at = t0 + args.seconds
                while time.monotonic() < end_at and proc.poll() is None:
                    time.sleep(min(1.0, max(0.05, end_at - time.monotonic())))
                    now = process_tree_cpu(root_proc)
                    now_t = time.monotonic()
                    if now and now_t > last_t:
                        step = sum(v - last.get(pid, 0.0) for pid, v in now.items())
                        peak = max(peak, 100.0 * step / (now_t - last_t))
                        last, last_t = now, now_t
                if proc.poll() is None and last_t > t0:
                    used = sum(v - start.get(pid, 0.0) for pid, v in last.items())
                    one_core = 100.0 * used / (last_t - t0)
                    result["one_core"] = one_core
                    result["machine"] = one_core / (psutil.cpu_count(logical=True) or 1)
                    result["peak_one_core"] = peak
                if before is not None and proc.poll() is None:
                    # (Taken once the measuring is over, so the screenshot costs the app nothing.)
                    after, result["screenshot"] = grab_screen(display)
            if proc.poll() is not None:
                result["crashed"] = True
                result["exit_code"] = proc.returncode
        finally:
            if proc.poll() is None:
                stop(proc)
    if before is not None and after is not None and before.size != after.size:
        # (A monitor plugged in or out, or the resolution changed, during the run: the two
        # screenshots cannot be compared, which says nothing about the mates.)
        result["screenshot"] = (f"the screen changed size between the screenshots "
                                f"({before.size[0]}x{before.size[1]}, then {after.size[0]}x{after.size[1]}), so they were not compared")
        after = None
    if before is not None and after is not None:
        result["seen"], result["changed_pixels"] = pictures_between(before, after)
        if args.logs:
            for shot, when in ((before, "before"), (after, "after")):
                path = args.logs / f"{name}-{run}-{when}.png"
                shot.save(path)
                result[f"screenshot_{when}"] = str(path)
    errors = r"^(SCRIPT ERROR|ERROR: .*(Parse Error|Invalid))"
    text = log_path.read_text(encoding="utf-8", errors="replace")
    result["script_errors"] = len(re.findall(errors, text, re.M))
    if file_log.is_file():
        # (The same lines can be in both: the larger count is the right one.)
        file_text = file_log.read_text(encoding="utf-8", errors="replace")
        result["script_errors"] = max(result["script_errors"], len(re.findall(errors, file_text, re.M)))
        text += "\n" + file_text
    # What drew the pictures: Godot says so as it starts ("... Using Device: Mesa - llvmpipe ...").
    device = re.search(r"^(OpenGL API|Vulkan|Direct3D|Metal).*$", text, re.M)
    result["renderer"] = device.group(0).strip() if device else ""
    shutil.rmtree(data, ignore_errors=True)  # (with --logs, the log is kept elsewhere)
    return result


def problems(args: argparse.Namespace, result: dict) -> tuple[list[str], bool]:
    """What went wrong in [result], as notes for the tables, and whether that fails the run."""
    notes, fails = [], False
    if result["crashed"]:
        notes.append(f"CRASHED: it stopped by itself, exit code {result['exit_code']}")
        fails = True
    if args.max_percent > 0 and result["one_core"] is not None and result["one_core"] > args.max_percent:
        notes.append(f"OVER {args.max_percent:g}%")
        fails = True
    if invisible(result):
        notes.append("NOT SEEN: no mate on the screenshot" + (f" ({result['screenshot_after']})" if result.get("screenshot_after") else ""))
        fails = True
    elif result.get("seen") is not None and result.get("mates") and result["seen"] < result["mates"]:
        # (Only a note: mates standing close together look like one.)
        notes.append(f"only {result['seen']} of {result['mates']} mates told apart on the screenshot")
    if result["script_errors"]:
        notes.append(f"{result['script_errors']} script errors in the log")
    return notes, fails


def describe(args: argparse.Namespace) -> str:
    """What is being measured, in a few words."""
    what = f"the exported build {args.game}" if args.game else f"{args.project} in {args.godot}"
    if args.headless:
        what += ", without a screen (nothing drawn)"
    return (args.label + ": " if args.label else "") + what


def invisible(result: dict) -> bool:
    """True when the screenshots worked and showed none of the mates."""
    return result.get("seen") == 0


def seen_text(result: dict) -> str:
    """What the screenshots showed, for the tables: "2/3" (mates seen, of the mates there are)."""
    if result.get("seen") is None:
        return "-"
    return f"{result['seen']}/{result['mates']}" if result.get("mates") else str(result["seen"])


def parse_args(argv: list[str]) -> argparse.Namespace:
    custom: list[str] = []
    if "--" in argv:
        cut = argv.index("--")
        argv, custom = argv[:cut], argv[cut + 1:]
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="Options after a lone -- go to the app (with --custom).")
    parser.add_argument("scenarios", nargs="*", help="which scenarios to run (default: %s)" % " ".join(DEFAULT_SCENARIOS))
    parser.add_argument("--list", action="store_true", help="list the scenarios and stop")
    parser.add_argument("--godot", default=os.environ.get("GODOT", "godot"), help="the Godot program (default: $GODOT or godot)")
    parser.add_argument("--project", type=Path, default=PROJECT, help="the project folder (default: this one)")
    parser.add_argument("--game", type=Path, default=None,
                        help="an exported build of the app to measure (BuddyStudioDesktop.exe, BuddyStudioDesktop.x86_64...) "
                             "instead of the project run by the Godot editor")
    parser.add_argument("--headless", action="store_true",
                        help="run without a screen (Godot's --headless): the app's own work alone, nothing drawn")
    parser.add_argument("--screenshots", action="store_true",
                        help="take a screenshot before and at the end of each run (kept in --logs) and fail a run "
                             "whose mates cannot be seen on it (needs Pillow)")
    parser.add_argument("--label", default="", help="what this set of runs is, for the table's heading (such as: release build)")
    parser.add_argument("--seconds", type=float, default=20.0, help="how long to measure each run (default 20)")
    parser.add_argument("--warmup", type=float, default=8.0, help="how long to let the app settle first (default 8)")
    parser.add_argument("--repeat", type=int, default=1, help="runs of each scenario; the lowest is reported (default 1)")
    parser.add_argument("--driver", default="", help="Godot's --rendering-driver, such as opengl3 or opengl3_angle")
    parser.add_argument("--godot-arg", action="append", default=[], help="another option for Godot itself (repeatable)")
    parser.add_argument("--xvfb", choices=["auto", "yes", "no"], default="auto",
                        help="on Linux, start a virtual screen (auto: when there is no DISPLAY)")
    parser.add_argument("--screen", default="1920x1080", help="the virtual screen's size (default 1920x1080)")
    parser.add_argument("--max-percent", type=float, default=0.0,
                        help="fail when a scenario uses more than this %% of one core (default: never)")
    parser.add_argument("--custom", action="store_true", help="also run the app with the options after --")
    parser.add_argument("--logs", type=Path, default=None, help="keep each run's Godot output in this folder")
    parser.add_argument("--json", type=Path, default=None, help="also write the results to this file")
    parser.add_argument("--summary", type=Path, default=None,
                        help="also add the table, in Markdown, to the end of this file (in GitHub Actions: "
                             "the file named by GITHUB_STEP_SUMMARY)")
    args = parser.parse_args(argv)
    args.custom_args = custom
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.list:
        widest = max(len(name) for name in SCENARIOS)
        for name, (what, _settings, app_args) in SCENARIOS.items():
            print(f"{name:{widest}} {what}{'  (' + ' '.join(app_args) + ')' if app_args else ''}")
        return 0
    names = args.scenarios or ([] if args.custom else DEFAULT_SCENARIOS)
    unknown = [n for n in names if n not in SCENARIOS]
    if unknown:
        print("No such scenario: %s (see --list)" % ", ".join(unknown), file=sys.stderr)
        return 2
    if args.headless and args.screenshots:
        print("--screenshots needs a screen: it cannot go with --headless", file=sys.stderr)
        return 2
    args.project = args.project.resolve()
    if args.game:
        args.game = args.game.resolve()
        if not args.game.is_file():
            print(f"There is no exported build at '{args.game}'", file=sys.stderr)
            return 2
    elif shutil.which(args.godot) is None and not Path(args.godot).is_file():
        print(f"Cannot find Godot at '{args.godot}': give --godot or set GODOT", file=sys.stderr)
        return 2
    elif not (args.project / ".godot").is_dir():
        print("Importing the project first (once)...")
        subprocess.run([args.godot, "--headless", "--path", str(args.project), "--import"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
    plan = [(n, SCENARIOS[n][1], SCENARIOS[n][2], SCENARIOS[n][0]) for n in names]
    if args.custom:
        plan.append(("custom", None, args.custom_args, "the app with: " + " ".join(args.custom_args)))

    want_xvfb = platform.system() == "Linux" and not args.headless and (
        args.xvfb == "yes" or (args.xvfb == "auto" and not os.environ.get("DISPLAY")))
    if want_xvfb and shutil.which("Xvfb") is None:
        print("There is no screen and no Xvfb to make one: install Xvfb (apt install xvfb)", file=sys.stderr)
        return 2
    cores = psutil.cpu_count(logical=True) or 1
    print(f"Measuring: {describe(args)}")
    print(f"Machine: {platform.system()} {platform.release()}, {cores} logical cores; "
          f"{args.warmup:g} s to settle, then {args.seconds:g} s measured, best of {max(1, args.repeat)}")
    results = []
    screen = VirtualScreen(args.screen) if want_xvfb else None
    args.own_screen = screen is not None
    if screen is not None:
        screen.__enter__()
    try:
        for name, settings, app_args, what in plan:
            runs = [run_one(args, name, settings, app_args, screen.display if screen else "", i + 1)
                    for i in range(max(1, args.repeat))]
            measured = [r for r in runs if r["one_core"] is not None and not r["crashed"]]
            best = min(measured, key=lambda r: r["one_core"]) if measured else runs[0]
            best["what"] = what
            crashed = [r for r in runs if r["crashed"]]
            if crashed:
                # (Reported with the run that stopped, so its exit code and log are the ones shown.)
                best = dict(best, crashed=True, exit_code=crashed[0]["exit_code"], log=crashed[0]["log"])
            best["script_errors"] = max(r["script_errors"] for r in runs)
            best["all_runs"] = [r["one_core"] for r in runs]
            # Any run whose mates could not be seen counts (it is reported with that run's pictures).
            hidden = [r for r in runs if invisible(r)]
            if hidden:
                best = dict(best, seen=0, screenshot_after=hidden[0].get("screenshot_after"))
            shots = [r["screenshot"] for r in runs if r.get("screenshot")]
            if shots and best.get("seen") is None:
                best["screenshot"] = shots[0]
            results.append(best)
            print(f"  {name}: " + (f"{best['one_core']:.1f}% of one core" if best["one_core"] is not None else "no measurement")
                  + (" - CRASHED (exit code %s, see %s)" % (best["exit_code"], best["log"]) if best["crashed"] else "")
                  + (f", mates seen: {seen_text(best)}" if args.screenshots else ""),
                  flush=True)
    finally:
        if screen is not None:
            screen.__exit__(None, None, None)

    print()
    print(f"{'Scenario':14} {'% of one core':>14} {'% of machine':>13} {'peak 1 s':>9} {'seen':>5}  What")
    failed = False
    for r in results:
        if r["one_core"] is None:
            cells = f"{'-':>14} {'-':>13} {'-':>9}"
        else:
            cells = f"{r['one_core']:>13.1f}% {r['machine']:>12.2f}% {r['peak_one_core']:>8.0f}%"
        notes, fails = problems(args, r)
        failed = failed or fails
        print(f"{r['scenario']:14} {cells} {seen_text(r):>5}  {r['what']}{'  [' + ', '.join(notes) + ']' if notes else ''}")
    for renderer in sorted({r.get("renderer", "") for r in results} - {""}):
        print("Drawn with: " + renderer)
    for reason in sorted({r.get("screenshot", "") for r in results} - {""}):
        print("Screenshots: " + reason + " (so the mates were not looked for)")
    if args.json:
        args.json.write_text(json.dumps({"machine": {"system": platform.system(), "cores": cores},
                                         "measured": describe(args), "results": results}, indent=2), encoding="utf-8")
    if args.summary:
        write_summary(args, results, cores)
    return 1 if failed else 0


def write_summary(args: argparse.Namespace, results: list[dict], cores: int) -> None:
    """Adds the results to the end of args.summary as a Markdown table."""
    program = "the exported release build" if args.game else "the project in the Godot editor program"
    lines = [f"### CPU use on {platform.system()} ({cores} logical cores){': ' + args.label if args.label else ''}", "",
             f"Measured: {program}{', without a screen (nothing drawn)' if args.headless else ''}. "
             f"{args.warmup:g} s to settle, then {args.seconds:g} s measured, best of {max(1, args.repeat)}. "
             "A machine without a graphics card draws in software, which costs far more than a real one.", "",
             "| Scenario | % of one core | % of the machine | Peak (1 s) | Mates seen | What |",
             "|---|---:|---:|---:|---:|---|"]
    for r in results:
        if r["one_core"] is None:
            cells = "- | - | -"
        else:
            cells = f"{r['one_core']:.1f}% | {r['machine']:.2f}% | {r['peak_one_core']:.0f}%"
        notes, _fails = problems(args, r)
        note = f" **({'; '.join(notes)})**" if notes else ""
        lines.append(f"| {r['scenario']} | {cells} | {seen_text(r)} | {r['what']}{note} |")
    for renderer in sorted({r.get("renderer", "") for r in results} - {""}):
        lines += ["", "Drawn with: " + renderer]
    for reason in sorted({r.get("screenshot", "") for r in results} - {""}):
        lines += ["", f"Screenshots: {reason} (so the mates were not looked for)"]
    with open(args.summary, "a", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
