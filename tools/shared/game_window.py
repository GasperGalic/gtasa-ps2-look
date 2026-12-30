import ctypes
import sys
import time
from collections.abc import Callable
from ctypes import wintypes

from PIL import ImageGrab

WINDOW_TITLE = "GTA: San Andreas"
EXTENDED_KEY = 0x100
KEY_ROWS = (("qwertyuiop", 0x10), ("asdfghjkl", 0x1E), ("zxcvbnm", 0x2C))
KEYS = {
    "esc": 0x01,
    "enter": 0x1C,
    "space": 0x39,
    "tab": 0x0F,
    "lshift": 0x2A,
    "lctrl": 0x1D,
    "up": 0x148,
    "down": 0x150,
    "left": 0x14B,
    "right": 0x14D,
    "f5": 0x3F,
    "f6": 0x40,
    "f7": 0x41,
    "f11": 0x57,
    **{
        letter: first + index
        for letters, first in KEY_ROWS
        for index, letter in enumerate(letters)
    },
}
BUTTONS = {"left": (2, 4), "right": (8, 16)}
MOUSE_MOVE, MOUSE_WHEEL = 0x1, 0x800
KEY_RELEASE, KEY_SCAN_CODE, KEY_EXTENDED = 2, 8, 1
ALT_KEY, SHOW_RESTORED = 0x12, 9
SCREEN_SIDES = (0, 1)
PICTURE_SIZE = (1280, 720)

user = ctypes.WinDLL("user32")
user.SetProcessDPIAware()


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("data", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra", ctypes.c_size_t),
    ]


class KeyInput(ctypes.Structure):
    _fields_ = [
        ("virtual_key", wintypes.WORD),
        ("scan_code", wintypes.WORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra", ctypes.c_size_t),
    ]


class InputData(ctypes.Union):
    _fields_ = [("mouse", MouseInput), ("key", KeyInput)]


class Input(ctypes.Structure):
    _fields_ = [("kind", wintypes.DWORD), ("data", InputData)]


def send(event: Input) -> None:
    user.SendInput(1, ctypes.byref(event), ctypes.sizeof(event))


def send_key(name: str, release: bool) -> None:
    code = KEYS[name]
    flags = KEY_SCAN_CODE
    flags |= KEY_EXTENDED if code & EXTENDED_KEY else 0
    flags |= KEY_RELEASE if release else 0

    event = Input(kind=1)
    event.data.key = KeyInput(0, code & 0xFF, flags, 0, 0)
    send(event)


def send_mouse(flags: int, dx: int = 0, dy: int = 0, data: int = 0) -> None:
    event = Input(kind=0)
    event.data.mouse = MouseInput(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)
    send(event)


def find_window() -> int | None:
    found: list[int] = []

    def check(window: int, _: int) -> bool:
        title = ctypes.create_unicode_buffer(200)
        user.GetWindowTextW(window, title, 200)
        if title.value.strip() == WINDOW_TITLE and user.IsWindowVisible(window):
            found.append(window)
        return True

    signature = (wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows(ctypes.WINFUNCTYPE(*signature)(check), 0)

    return found[0] if found else None


def is_in_front() -> bool:
    return bool(user.GetForegroundWindow() == find_window())


def fills_main_screen() -> bool:
    window = find_window()
    if window is None:
        return False

    area = wintypes.RECT()
    user.GetWindowRect(window, ctypes.byref(area))

    screen = [user.GetSystemMetrics(side) for side in SCREEN_SIDES]
    starts_at_corner = area.left <= 0 and area.top <= 0
    return starts_at_corner and all(
        end >= side
        for end, side in zip((area.right, area.bottom), screen, strict=True)
    )


def focus() -> None:
    window = find_window()
    if window is None:
        return

    user.ShowWindow(window, SHOW_RESTORED)
    user.keybd_event(ALT_KEY, 0, 0, 0)
    user.SetForegroundWindow(window)
    user.keybd_event(ALT_KEY, 0, KEY_RELEASE, 0)


def press(name: str, seconds: float = 0.1, pause: float = 0.15) -> None:
    send_key(name, release=False)
    time.sleep(seconds)
    send_key(name, release=True)
    time.sleep(pause)


def type_text(text: str) -> None:
    for letter in text:
        if is_in_front():
            press(letter, 0.04, 0.04)


def move_mouse(dx: int, dy: int) -> None:
    for _ in range(10):
        send_mouse(MOUSE_MOVE, dx // 10, dy // 10)
        time.sleep(0.02)


def click(button: str, seconds: float = 0.1) -> None:
    down, up = BUTTONS[button]
    send_mouse(down)
    time.sleep(seconds)
    send_mouse(up)


def turn_wheel(steps: int) -> None:
    send_mouse(MOUSE_WHEEL, data=steps * 120)
    time.sleep(0.4)


def save_picture(path: str) -> None:
    ImageGrab.grab().resize(PICTURE_SIZE).save(path)


def named_with_seconds(
    action: Callable[[str, float], None],
) -> Callable[[str], None]:
    def run(value: str) -> None:
        name, _, seconds = value.partition(":")
        action(name, float(seconds or 0.1))

    return run


def move_mouse_step(value: str) -> None:
    dx, dy = map(int, value.split(","))
    move_mouse(dx, dy)


INPUT_STEPS: dict[str, Callable[[str], None]] = {
    "k": named_with_seconds(press),
    "b": named_with_seconds(click),
    "down": lambda name: send_key(name, release=False),
    "bd": lambda button: send_mouse(BUTTONS[button][0]),
    "m": move_mouse_step,
    "wheel": lambda steps: turn_wheel(int(steps)),
    "t": type_text,
}
OTHER_STEPS: dict[str, Callable[[str], None]] = {
    "up": lambda name: send_key(name, release=True),
    "bu": lambda button: send_mouse(BUTTONS[button][1]),
    "w": lambda seconds: time.sleep(float(seconds)),
    "s": save_picture,
    "f": lambda _: focus(),
}


def run_steps(*steps: str) -> bool:
    for step in steps:
        name, _, value = step.partition(":")
        if name in INPUT_STEPS and not is_in_front():
            print("The game is not in front. Stopped before", step)
            return False

        (INPUT_STEPS.get(name) or OTHER_STEPS[name])(value)
    return True


if __name__ == "__main__":
    sys.exit(0 if run_steps(*sys.argv[1:]) else 1)
