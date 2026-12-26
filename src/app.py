import sys
import tkinter as tk
from math import cos, pi, sin
from pathlib import Path
from random import randrange
from tkinter import messagebox

from src.game import NAMES, Game

INK = "#302e25"
PAPER = "#ead8aa"
COLORS = ["#a94432", "#386280", "#53805b", "#996a29"]
FILL = {
    "field": "#dfcd98",
    "wood": "#b9bf83",
    "hill": "#ceb383",
    "sea": "#89adb1",
    "town": "#efd8a2",
    "fort": "#efd8a2",
}
SAVE = Path.home() / "Library/Application Support/Hex Frontiers/campaign.sqlite3"


def center(p):
    x, y = p
    return 40 + 52 * x + 26 * (y % 2), 47 + 45 * y


def polygon(x, y, r):
    return [(x + r * cos(a * pi / 6), y + r * sin(a * pi / 6)) for a in range(1, 12, 2)]


class App:
    def __init__(self, root, path=SAVE):
        root.title("Hex Frontiers")
        root.resizable(False, False)
        self.path = path
        self.game = Game()
        self.selected = None
        self.edit = False
        self.c = tk.Canvas(root, width=1060, height=620, bg=INK, highlightthickness=0)
        self.c.pack()
        self.c.bind("<Button-1>", self.click)
        self.draw("Select a red army, then a lit neighbour.")

    def label(self, x, y, s, size=14, color=INK, anchor="center"):
        self.c.create_text(
            x, y, text=s, font=("Georgia", size), fill=color, anchor=anchor
        )

    def terrain(self, x, y, land):
        if land == "wood":
            for dx, dy in [(-9, 3), (8, 5), (0, -5)]:
                self.c.create_polygon(
                    x + dx - 6,
                    y + dy + 6,
                    x + dx,
                    y + dy - 9,
                    x + dx + 6,
                    y + dy + 6,
                    fill="#596a42",
                )
        elif land == "hill":
            self.c.create_line(
                x - 16,
                y + 5,
                x - 6,
                y - 8,
                x,
                y,
                x + 7,
                y - 11,
                x + 16,
                y + 5,
                fill="#795a37",
                width=2,
            )
        elif land == "sea":
            self.label(x, y, "∿ ∿", 13, "#517c85")

    def tile(self, p, t, lit):
        x, y = center(p)
        color = COLORS[t.owner] if t.owner >= 0 else FILL[t.land]
        self.c.create_polygon(polygon(x, y, 30), fill=color, outline="#8c784f")
        if lit:
            self.c.create_polygon(
                polygon(x, y, 27), outline="#fff4b0", width=3, fill=""
            )
        self.terrain(x, y, t.land)
        self.marker(x, y, t)

    def marker(self, x, y, t):
        if t.land in ("town", "fort"):
            self.label(
                x,
                y - 13,
                "♜" if t.land == "fort" else "◆",
                14,
                "#ffedbc" if t.owner >= 0 else INK,
            )
        if t.troops:
            self.c.create_oval(x - 12, y - 6, x + 12, y + 17, fill=INK, outline=PAPER)
            self.label(x, y + 5, t.troops, 13, "white")

    def draw(self, msg):
        c = self.c
        c.delete("all")
        c.create_rectangle(8, 8, 824, 539, fill=PAPER, outline="#ba9c56", width=3)
        g = self.game
        lit = (
            g.targets(self.selected, 0) + [self.selected]
            if g.actions and not g.result()
            else []
        )
        for p, t in g.board.items():
            self.tile(p, t, p in lit)
        self.label(26, 565, g.result() or msg, 18, PAPER, "w")
        self.label(
            26,
            597,
            "Leave one behind  •  Hills defend +1  •  ◆ Town +3  •  ♜ Fort +5  •  Capture all rival home forts",
            14,
            PAPER,
            "w",
        )
        self.label(941, 36, "Hex Frontiers", 26, PAPER)
        self.label(941, 72, f"TURN {g.round}    /    {g.actions} ORDERS", 15, PAPER)
        for i, name in enumerate(NAMES):
            self.banner(i, name)
        self.buttons()

    def banner(self, i, name):
        y = 114 + 33 * i
        self.c.create_rectangle(849, y - 9, 867, y + 9, fill=COLORS[i], outline=PAPER)
        self.label(878, y, name + (" • You" if i == 0 else ""), 15, PAPER, "w")
        count = sum(t.troops for t in self.game.board.values() if t.owner == i)
        self.label(1030, y, count, 14, PAPER, "e")

    def buttons(self):
        g = self.game
        labels = [
            "End turn",
            "Save",
            "Load",
            "New map",
            f"Water target  {g.water:.0%}",
            "Finish editing" if self.edit else "Edit terrain",
        ]
        for i, s in enumerate(labels):
            y = 264 + i * 49
            self.c.create_rectangle(
                847,
                y - 19,
                1037,
                y + 19,
                fill=PAPER if i == 0 else "#484332",
                outline="#b69450",
            )
            self.label(942, y, s, 16, INK if i == 0 else PAPER)
        self.label(942, 579, f"CHART   № {g.seed}", 14, PAPER)

    def click(self, event):
        if event.x >= 847:
            self.button(event.x, event.y)
            return
        p = min(self.game.board, key=lambda q: self.distance(q, event))
        if self.distance(p, event) < 30**2:
            self.play(p)

    def distance(self, p, event):
        x, y = center(p)
        return (x - event.x) ** 2 + (y - event.y) ** 2

    def play(self, p):
        g = self.game
        if self.edit:
            self.change(p)
            return
        if g.result() or not g.actions:
            self.draw("No orders left. End your turn.")
            return
        self.order(p)

    def order(self, p):
        g = self.game
        if g.move(self.selected, p):
            self.selected = None
            self.draw(
                "Order executed." if g.actions else "No orders left. End your turn."
            )
            return
        self.selected = p if g.targets(p, 0) else None
        self.draw(
            "Choose a lit destination."
            if self.selected
            else "Select a red army of at least two."
        )

    def change(self, p):
        t = self.game.board[p]
        cycle = {"field": "wood", "wood": "hill", "hill": "sea", "sea": "field"}
        if t.owner == -1 and t.land in cycle:
            t.land = cycle[t.land]
            if t.land == "sea" and not self.game.connected():
                t.land = "field"
                self.draw("Sea skipped to keep towns and forts connected.")
                return
        self.draw("Editing • Click empty tiles to cycle terrain. Keep routes open.")

    def button(self, x, y):
        i = round((y - 264) / 49)
        if x > 1037 or abs(y - 264 - 49 * i) > 19 or i not in range(6):
            return
        self.selected = None
        operations = [self.end, self.save, self.load, self.new, self.water, self.toggle]
        self.draw(operations[i]())

    def end(self):
        self.edit = False
        self.game.end_turn()
        return "Reinforcements arrived. Select an army."

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.game.save(self.path)
        return "Campaign saved."

    def load(self):
        if not self.path.exists():
            return "No saved campaign yet."
        self.game = Game.load(self.path)
        self.edit = False
        return "Campaign restored."

    def new(self, water=None):
        if not messagebox.askyesno(
            "New map", "Replace the current board? Unsaved progress will be lost."
        ):
            return "Current map retained."
        self.game = Game(randrange(100000), self.game.water if water is None else water)
        self.edit = False
        return "New campaign. You command Albion."

    def water(self):
        return self.new({0.15: 0.35, 0.35: 0.0, 0.0: 0.15}[self.game.water])

    def toggle(self):
        if self.game.round != 1 or self.game.actions != 5:
            return "Terrain can only be edited before your first order."
        self.edit = not self.edit
        return (
            "Click empty tiles to change terrain." if self.edit else "Ready for orders."
        )


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    if "--smoke" in sys.argv:
        root.after(500, root.destroy)
    root.mainloop()
