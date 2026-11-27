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

Needs Python 3.8 or newer and psutil (python3 -m pip install psutil). Godot comes from
--godot, else the GODOT environment variable, else "godot" on the PATH. On Linux without a
screen (a CI runner, a container) it starts its own virtual screen with Xvfb.

Exit code: 0 when every scenario ran; 1 when the app crashed (stopped by itself) in one, or one
used more than --max-percent of one core (when that is given); 2 for a mistake in the options.
A computer with no graphics card (most CI runners) draws in software, which costs far more CPU
than a real graphics card does, so treat CI numbers as an upper bound, not as what users see.
"""

from __future__ import annotations

import argparse
import json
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
    "kori-nap": ("Kori asleep", {**STILL, "mates": [{"character": "kori"}]}, ["--nap"]),
    "kori-lively": ("Kori as installed (walks and dances on its own)", {"mates": [{"character": "kori"}]}, []),
}
DEFAULT_SCENARIOS = ["kori-still", "lark-still", "remix-still", "three-still", "kori-dance", "kori-nap"]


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
    command = [args.godot, "--path", str(args.project)]
    if args.driver:
        command += ["--rendering-driver", args.driver]
    command += args.godot_arg + ["--"] + app_args
    log_path = (args.logs / f"{name}-{run}.log") if args.logs else data / "godot.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    result = {"scenario": name, "run": run, "crashed": False, "exit_code": None, "one_core": None,
              "machine": None, "peak_one_core": None, "script_errors": 0, "log": str(log_path)}
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(command, cwd=args.project, env=env, stdout=log, stderr=subprocess.STDOUT)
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
            if proc.poll() is not None:
                result["crashed"] = True
                result["exit_code"] = proc.returncode
        finally:
            if proc.poll() is None:
                stop(proc)
    text = log_path.read_text(encoding="utf-8", errors="replace")
    result["script_errors"] = len(re.findall(r"^(SCRIPT ERROR|ERROR: .*(Parse Error|Invalid))", text, re.M))
    # What drew the pictures: Godot says so as it starts ("... Using Device: Mesa - llvmpipe ...").
    device = re.search(r"^(OpenGL API|Vulkan|Direct3D|Metal).*$", text, re.M)
    result["renderer"] = device.group(0).strip() if device else ""
    shutil.rmtree(data, ignore_errors=True)  # (with --logs, the log is kept elsewhere)
    return result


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
        for name, (what, _settings, app_args) in SCENARIOS.items():
            print(f"{name:13} {what}{'  (' + ' '.join(app_args) + ')' if app_args else ''}")
        return 0
    names = args.scenarios or ([] if args.custom else DEFAULT_SCENARIOS)
    unknown = [n for n in names if n not in SCENARIOS]
    if unknown:
        print("No such scenario: %s (see --list)" % ", ".join(unknown), file=sys.stderr)
        return 2
    if shutil.which(args.godot) is None and not Path(args.godot).is_file():
        print(f"Cannot find Godot at '{args.godot}': give --godot or set GODOT", file=sys.stderr)
        return 2
    args.project = args.project.resolve()
    if not (args.project / ".godot").is_dir():
        print("Importing the project first (once)...")
        subprocess.run([args.godot, "--headless", "--path", str(args.project), "--import"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
    plan = [(n, SCENARIOS[n][1], SCENARIOS[n][2], SCENARIOS[n][0]) for n in names]
    if args.custom:
        plan.append(("custom", None, args.custom_args, "the app with: " + " ".join(args.custom_args)))

    want_xvfb = platform.system() == "Linux" and (args.xvfb == "yes" or (args.xvfb == "auto" and not os.environ.get("DISPLAY")))
    if want_xvfb and shutil.which("Xvfb") is None:
        print("There is no screen and no Xvfb to make one: install Xvfb (apt install xvfb)", file=sys.stderr)
        return 2
    cores = psutil.cpu_count(logical=True) or 1
    print(f"Godot: {args.godot}   project: {args.project}")
    print(f"Machine: {platform.system()} {platform.release()}, {cores} logical cores; "
          f"{args.warmup:g} s to settle, then {args.seconds:g} s measured, best of {max(1, args.repeat)}")
    results = []
    screen = VirtualScreen(args.screen) if want_xvfb else None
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
            results.append(best)
            print(f"  {name}: " + (f"{best['one_core']:.1f}% of one core" if best["one_core"] is not None else "no measurement")
                  + (" - CRASHED (exit code %s, see %s)" % (best["exit_code"], best["log"]) if best["crashed"] else ""),
                  flush=True)
    finally:
        if screen is not None:
            screen.__exit__(None, None, None)

    print()
    print(f"{'Scenario':14} {'% of one core':>14} {'% of machine':>13} {'peak 1 s':>9}  What")
    failed = False
    for r in results:
        if r["one_core"] is None:
            cells = f"{'-':>14} {'-':>13} {'-':>9}"
        else:
            cells = f"{r['one_core']:>13.1f}% {r['machine']:>12.2f}% {r['peak_one_core']:>8.0f}%"
        notes = []
        if r["crashed"]:
            notes.append(f"CRASHED: it stopped by itself, exit code {r['exit_code']}")
            failed = True
        if args.max_percent > 0 and r["one_core"] is not None and r["one_core"] > args.max_percent:
            notes.append(f"OVER {args.max_percent:g}%")
            failed = True
        if r["script_errors"]:
            notes.append(f"{r['script_errors']} script errors in the log")
        print(f"{r['scenario']:14} {cells}  {r['what']}{'  [' + ', '.join(notes) + ']' if notes else ''}")
    for renderer in sorted({r.get("renderer", "") for r in results} - {""}):
        print("Drawn with: " + renderer)
    if args.json:
        args.json.write_text(json.dumps({"machine": {"system": platform.system(), "cores": cores},
                                         "results": results}, indent=2), encoding="utf-8")
    if args.summary:
        write_summary(args, results, cores)
    return 1 if failed else 0


def write_summary(args: argparse.Namespace, results: list[dict], cores: int) -> None:
    """Adds the results to the end of args.summary as a Markdown table."""
    lines = [f"### CPU use on {platform.system()} ({cores} logical cores)", "",
             f"{args.warmup:g} s to settle, then {args.seconds:g} s measured, best of {max(1, args.repeat)}. "
             "A machine without a graphics card draws in software, which costs far more than a real one.", "",
             "| Scenario | % of one core | % of the machine | Peak (1 s) | What |", "|---|---:|---:|---:|---|"]
    for r in results:
        if r["one_core"] is None:
            cells = "- | - | -"
        else:
            cells = f"{r['one_core']:.1f}% | {r['machine']:.2f}% | {r['peak_one_core']:.0f}%"
        note = f" **(crashed: exit code {r['exit_code']})**" if r["crashed"] else ""
        lines.append(f"| {r['scenario']} | {cells} | {r['what']}{note} |")
    for renderer in sorted({r.get("renderer", "") for r in results} - {""}):
        lines += ["", "Drawn with: " + renderer]
    with open(args.summary, "a", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
