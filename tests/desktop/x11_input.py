#!/usr/bin/env python3
"""Real mouse and key input for the desktop tour (tests/desktop/desktop_tour.gd), through the
X Test extension, so the app gets them exactly as if a person had used the mouse.

    python3 x11_input.py move X Y
    python3 x11_input.py click X Y [BUTTON]       # BUTTON 1 left (default), 2 middle, 3 right
    python3 x11_input.py double X Y
    python3 x11_input.py drag X0 Y0 X1 Y1 [SECONDS]
    python3 x11_input.py stroke X Y WIDTH [TIMES] [SECONDS]   # to and fro, no button held
    python3 x11_input.py wheel X Y [NOTCHES]
    python3 x11_input.py key NAME                 # an X key name, such as Escape
    python3 x11_input.py raise WINDOW             # puts a window (its X id) in front of the others
    python3 x11_input.py serve                    # the commands above, one a line, from stdin

The tour keeps one helper running with "serve" and sends it its commands, so each one happens
at once (starting Python and the X libraries for every click takes a few tenths of a second,
long enough for a dancing mate to move from where the click was aimed).

Linux with X11 (or Xvfb) only; needs libX11 and libXtst, which every desktop has.
"""
import ctypes
import ctypes.util
import sys
import time

x11 = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
xtst = ctypes.CDLL(ctypes.util.find_library("Xtst") or "libXtst.so.6")
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
x11.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]

display = x11.XOpenDisplay(None)
if not display:
    sys.exit("No X display (is DISPLAY set?)")


def move(x, y):
    xtst.XTestFakeMotionEvent(display, -1, int(x), int(y), 0)
    x11.XFlush(display)


def button(number, down):
    xtst.XTestFakeButtonEvent(display, number, 1 if down else 0, 0)
    x11.XFlush(display)


def click(x, y, number=1):
    move(x, y)
    time.sleep(0.05)
    button(number, True)
    time.sleep(0.06)
    button(number, False)


def main(args):
    action = args[0]
    if action == "move":
        move(float(args[1]), float(args[2]))
    elif action == "click":
        click(float(args[1]), float(args[2]), int(args[3]) if len(args) > 3 else 1)
    elif action == "double":
        click(float(args[1]), float(args[2]))
        time.sleep(0.08)
        click(float(args[1]), float(args[2]))
    elif action == "drag":
        x0, y0, x1, y1 = (float(a) for a in args[1:5])
        seconds = float(args[5]) if len(args) > 5 else 0.6
        move(x0, y0)
        time.sleep(0.05)
        button(1, True)
        steps = max(2, int(seconds * 60))
        for i in range(1, steps + 1):
            move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
            time.sleep(seconds / steps)
        time.sleep(0.05)
        button(1, False)
    elif action == "stroke":
        # Petting: the pointer to and fro across x, y (width wide, so many times), no button held.
        x, y, width = (float(a) for a in args[1:4])
        times = int(args[4]) if len(args) > 4 else 6
        seconds = float(args[5]) if len(args) > 5 else 1.2
        steps = 8
        for i in range(times):
            for j in range(steps + 1):
                part = j / steps if i % 2 == 0 else 1 - j / steps
                move(x - width / 2 + width * part, y)
                time.sleep(seconds / times / steps)
    elif action == "wheel":
        # The mouse wheel turned at x, y, n notches (button 5 is down, 4 up).
        move(float(args[1]), float(args[2]))
        time.sleep(0.05)
        for _ in range(int(args[3]) if len(args) > 3 else 4):
            button(5, True)
            button(5, False)
            time.sleep(0.08)
    elif action == "key":
        code = x11.XKeysymToKeycode(display, x11.XStringToKeysym(args[1].encode()))
        xtst.XTestFakeKeyEvent(display, code, 1, 0)
        x11.XFlush(display)
        time.sleep(0.04)
        xtst.XTestFakeKeyEvent(display, code, 0, 0)
        x11.XFlush(display)
    elif action == "raise":
        # In front of every other window: the tour runs with no window manager, so nothing else
        # decides which window is in front.
        x11.XRaiseWindow(display, int(args[1]))
        x11.XFlush(display)
    elif action == "serve":
        while True:
            line = sys.stdin.readline()
            words = line.split()
            if not line or words == ["quit"]:
                break
            if words:
                main(words)
    else:
        sys.exit("Unknown action: %s" % action)


if __name__ == "__main__":
    main(sys.argv[1:])
