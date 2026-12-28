import sys
import time
import math
import struct

from tools.launcher import pk
from tools.shared.game_window import (
    MOUSE_MOVE,
    is_in_front,
    send_key,
    send_mouse,
)


def ru(a):
    return struct.unpack("<I", pk.rd(a))[0]


def f3(a):
    return struct.unpack("<fff", pk.rd(a, 12))


def ped():
    return ru(0xC0F0D0)


def st():
    p = ped()
    m = ru(p + 0x14)
    return f3(m + 0x30), f3(m + 0x10)


def face(x, y, n=25):
    for _ in range(n):
        (px, py, _z), _f = st()
        c = ru(0xBFB448 + 0x14)
        fr = f3(c + 0x10)

        want = math.atan2(y - py, x - px)
        have = math.atan2(fr[1], fr[0])
        d = (want - have + math.pi) % (2 * math.pi) - math.pi

        if abs(d) < 0.03:
            return d

        send_mouse(MOUSE_MOVE, int(max(-60, min(60, -d * 45))))
        time.sleep(0.09)
    return d


if __name__ == "__main__":
    print("pos", st())
    for a in sys.argv[2:]:
        t = [float(v) for v in a.split(",")]
        tol = t[2] if len(t) > 2 else 1
        face(t[0], t[1])
        send_key("w", release=False)
        t0 = time.time()
        last = None
        while time.time() - t0 < 25 and is_in_front():
            p = st()[0]
            if math.hypot(t[0] - p[0], t[1] - p[1]) < tol:
                break
            if last and abs(p[2] - last[2]) > 50:
                print("interior change")
                break
            last = p
            face(t[0], t[1], 2)
            time.sleep(0.05)
        send_key("w", release=True)
        print(a, "->", [round(v, 1) for v in st()[0]])
