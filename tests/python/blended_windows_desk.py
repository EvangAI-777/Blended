# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Hands and eyes for `blended_window_test.py` on Windows: mouse, keyboard and pictures of the screen.

It understands the few words of xdotool that the test uses, so the cases are the same on Linux and Windows.
Windows gets the clicks and keys the way a real mouse and keyboard send them (SendInput). There's no virtual
screen here: it takes over the mouse and the keyboard of the computer until the test is done.
"""

import ctypes
import subprocess
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)

# Without this, Windows gives scaled numbers on a screen that isn't at 100%.
user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


class MouseInput(ctypes.Structure):
    _fields_ = (("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_void_p))


class KeyInput(ctypes.Structure):
    _fields_ = (("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_void_p))


class Input(ctypes.Structure):
    class Either(ctypes.Union):
        _fields_ = (("mouse", MouseInput), ("key", KeyInput))

    _anonymous_ = ("either",)
    _fields_ = (("type", wintypes.DWORD), ("either", Either))


user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
user32.VkKeyScanW.restype = ctypes.c_short
WindowCallback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [WindowCallback, wintypes.LPARAM]
user32.IsWindowVisible.argtypes = user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]

SHIFT, CTRL, ALT = 0x10, 0x11, 0x12
KEYS = {
    "shift": SHIFT, "ctrl": CTRL, "alt": ALT, "Return": 0x0D, "Tab": 0x09, "Escape": 0x1B, "Delete": 0x2E,
    "Home": 0x24, "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28, "comma": 0xBC,
    **{"F{}".format(n): 0x6F + n for n in range(1, 13)},
}
# These have a twin on the number pad, and Windows tells them apart by this flag.
EXTENDED = {0x24, 0x25, 0x26, 0x27, 0x28, 0x2E}
BUTTONS = {1: (0x02, 0x04), 2: (0x20, 0x40), 3: (0x08, 0x10)}  # down, up
WHEEL = {4: 120, 5: -120}


def send(event):
    if user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(Input)) != 1:
        raise OSError("Windows didn't take the click or key (error {})".format(ctypes.get_last_error()))
    time.sleep(0.02)


def key(code, down):
    flags = (0 if down else 0x02) | (0x01 if code in EXTENDED else 0)
    event = Input(type=1)
    event.key = KeyInput(code, user32.MapVirtualKeyW(code, 0), flags, 0, None)
    send(event)


def press(codes):
    for code in codes:
        key(code, True)
    for code in reversed(codes):
        key(code, False)


def mouse(flags, data=0):
    event = Input(type=0)
    event.mouse = MouseInput(0, 0, data & 0xFFFFFFFF, flags, 0, None)
    send(event)


def windows():
    """Every window that can be seen: its handle, the program it belongs to, and its name."""
    found = []

    def one(handle, _):
        if user32.IsWindowVisible(handle):
            text = ctypes.create_unicode_buffer(300)
            user32.GetWindowTextW(handle, text, 300)
            process = wintypes.DWORD()
            user32.GetWindowThreadProcessId(handle, ctypes.byref(process))
            if text.value:
                found.append((handle, process.value, text.value))
        return True

    user32.EnumWindows(WindowCallback(one), 0)
    return found


def screen_size():
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def to_front(process):
    """Blended in front of everything else, as if a person had started it. Windows only lets the program in front
    decide that, or the one that a key was just pressed for."""
    for handle, owner, _name in windows():
        if owner == process:
            press([ALT])
            user32.SetForegroundWindow(handle)
            return


def tool(*args):
    words = [str(arg) for arg in args]
    verb = words.pop(0)
    if verb == "mousemove":
        if not user32.SetCursorPos(int(words[0]), int(words[1])):
            raise OSError("Windows didn't move the mouse")
        mouse(0x01)  # Moved by nothing, so Windows tells the window below it.
    elif verb in {"click", "mousedown", "mouseup"}:
        button = int(words[0])
        if button in WHEEL:
            mouse(0x0800, WHEEL[button])
            return
        for flag, when in zip(BUTTONS[button], ("mousedown", "mouseup")):
            if verb in ("click", when):
                mouse(flag)
    elif verb == "key":
        codes = []
        for word in words[-1].split("+"):
            codes.append(KEYS.get(word) or user32.VkKeyScanW(word) & 0xFF)
        press(codes)
    elif verb == "type":
        for letter in words[-1]:
            code = user32.VkKeyScanW(letter)
            if code == -1:
                raise OSError("no key for {!r}".format(letter))
            held = [vk for bit, vk in ((1, SHIFT), (2, CTRL), (4, ALT)) if code >> 8 & bit]
            press([*held, code & 0xFF])
            time.sleep(0.04)
    else:
        raise ValueError("unknown: " + verb)


def picture(path):
    from PIL import ImageGrab
    ImageGrab.grab().save(path)


def names():
    return "\n".join(name for _handle, _process, name in windows())


def clear():
    """Other windows out of the way, the one this runs in included."""
    for handle, _process, name in windows():
        if name != "Program Manager":
            user32.ShowWindow(handle, 6)


def kill(process):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=False, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
