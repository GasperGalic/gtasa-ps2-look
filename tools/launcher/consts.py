b = open(
    r"C:\Program Files\Rockstar Games\Grand Theft Auto San Andreas\gta_sa.exe",
    "rb",
).read()


def f2v(o):
    return (
        o - 0x400 + 0x401000
        if o < 0x49CE00
        else o - 0x49D400 + 0x89F000
        if 0x49D400 <= o < 0x511200
        else o - 0x511200 + 0x913000
    )


def v2f(a):
    return (
        a - 0x401000 + 0x400
        if a < 0x89E000
        else a - 0x89F000 + 0x49D400
        if a < 0x913000
        else a - 0x913000 + 0x511200
    )


def find(p, lo=0, hi=None):
    i = lo - 1
    r = []
    while (i := b.find(p, i + 1, hi or len(b))) >= 0:
        r.append(i)
    return r
