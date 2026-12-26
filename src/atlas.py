"""Small vector engravings and political borders for the campaign chart."""

from functools import cache
from math import cos, pi, sin

from src.game import FORTS, TOWNS, neighbors

INK = "#202c2b"
PAPER = "#efdeb5"
GOLD = "#e9c47a"
COLORS = ("#a13628", "#305e88", "#34654c", "#975c17")
TINT_PERCENT = 27
PLACES = dict(
    zip(
        FORTS + TOWNS,
        ("Alden", "Ravel", "Orsina", "Sarn", "Mere", "Varna", "Linden", "Riga", "Elms"),
    )
)
FILL = {
    "field": "#e6d3a6",
    "wood": "#bdc393",
    "hill": "#d7be92",
    "sea": "#77a4a9",
    "town": "#ecdbb1",
    "fort": "#e9d29b",
    "port": "#d6ce9f",
}
RURAL = ("#e0cda0", "#e6d3a6", "#eadab1", "#e4d3a2", "#e9d6a5")


def center(p):
    x, y = p
    return 40 + 52 * x + 26 * (y % 2), 47 + 45 * y


def polygon(x, y, r):
    return [(x + r * cos(a * pi / 6), y + r * sin(a * pi / 6)) for a in range(1, 12, 2)]


@cache
def tint(base, owner):
    channels = []
    for start in (1, 3, 5):
        original = int(base[start : start + 2], 16)
        faction = int(COLORS[owner][start : start + 2], 16)
        value = round(original + (faction - original) * TINT_PERCENT / 100)
        channels.append(f"{value:02x}")
    return "#" + "".join(channels)


def ground(p, t):
    base = terrain_color(p, t)
    if t.owner < 0 or t.land == "sea":
        return base
    return tint(base, t.owner)


def terrain_color(p, t):
    if t.land == "field":
        x, y = p
        return RURAL[(x * 17 + y * 3 + x * y) % len(RURAL)]
    return FILL[t.land]


def trees(c, x, y):
    for dx, dy in ((-10, -4), (4, -7), (12, 4), (-4, 6)):
        a, b = x + dx, y + dy
        c.create_line(a, b + 2, a, b + 9, fill="#453f2d", width=2)
        c.create_polygon(
            a - 7, b + 5, a, b - 10, a + 7, b + 5, fill="#355441", outline="#414c32"
        )
        c.create_polygon(a - 5, b + 3, a, b - 9, a, b + 2, fill="#80905a")


def peaks(c, x, y):
    for dx, dy, h in ((-9, 6, 16), (5, 8, 25)):
        a, b = x + dx, y + dy
        c.create_polygon(
            a - 13, b, a, b - h, a + 14, b, fill="#f7e3b4", outline="#67513b"
        )
        c.create_polygon(a, b - h, a + 14, b, a - 3, b - 4, fill="#84664c")
        c.create_polygon(
            a - 5,
            b - h + 10,
            a,
            b - h + 1,
            a + 5,
            b - h + 10,
            a,
            b - h + 7,
            fill="#fff7df",
        )
        for d in (3, 7, 11):
            c.create_line(a - d, b - 1, a - d + 3, b - 6, fill="#a28258")


def waves(c, x, y):
    for d in (-6, 2, 10):
        c.create_line(
            x - 13,
            y + d,
            x - 8,
            y + d - 4,
            x,
            y + d + 3,
            x + 7,
            y + d - 4,
            x + 13,
            y + d,
            fill="#b5d2c8",
            smooth=True,
        )


def harbor(c, x, y):
    c.create_oval(
        x - 11, y - 11, x + 11, y + 11, fill="#264e59", outline=PAPER, width=2
    )
    c.create_oval(x - 2, y - 8, x + 2, y - 4, outline=PAPER)
    c.create_line(x, y - 4, x, y + 7, fill=PAPER, width=2)
    c.create_line(x - 4, y - 2, x + 4, y - 2, fill=PAPER)
    c.create_line(
        x - 7,
        y + 2,
        x - 5,
        y + 6,
        x,
        y + 7,
        x + 5,
        y + 6,
        x + 7,
        y + 2,
        fill=PAPER,
        width=2,
    )


def town(c, x, y):
    for dx, dy in ((0, -5), (-7, 1), (6, 2)):
        a, b = x + dx, y + dy
        c.create_rectangle(
            a - 5, b - 3, a + 5, b + 5, fill="#fff1cd", outline="#574732"
        )
        c.create_polygon(
            a - 7, b - 3, a, b - 10, a + 7, b - 3, fill="#a94f34", outline="#574732"
        )
        c.create_rectangle(a - 1, b, a + 1, b + 4, fill="#513d2d", outline="")


def castle(c, x, y):
    c.create_rectangle(x - 12, y - 4, x + 12, y + 6, fill="#ffedbc", outline=INK)
    for dx in (-10, 0, 10):
        a = x + dx
        c.create_rectangle(a - 3, y - 9, a + 3, y + 5, fill="#ffe8b5", outline=INK)
        c.create_polygon(a - 5, y - 9, a, y - 15, a + 5, y - 9, fill=INK)
        c.create_line(a, y - 6, a, y - 2, fill=INK, width=2)


def field(c, x, y):
    if (x + y) % 3:
        return
    for d in (-4, 0, 4):
        c.create_line(x + d - 5, y - 6, x + d + 3, y + 3, fill="#ad995f")


ART = {
    "wood": trees,
    "hill": peaks,
    "sea": waves,
    "port": harbor,
    "town": town,
    "fort": castle,
    "field": field,
}


def edges(c, board, p, t):
    x, y = center(p)
    points = polygon(x, y, 30)
    for n, side in zip(neighbors(p), (2, 5, 3, 4, 1, 0)):
        other = board.get(n)
        color = boundary(t, other)
        if color:
            c.create_line(points[side], points[(side + 1) % 6], width=2, fill=color)


def boundary(t, other):
    if not other:
        return "#85683e"
    if t.land == "sea":
        return None
    if other.land == "sea":
        return "#456968"
    if t.owner >= 0 and t.owner != other.owner:
        return COLORS[t.owner]
    return None
