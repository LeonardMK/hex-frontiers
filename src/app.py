import sys
import tkinter as tk
from pathlib import Path
from random import randrange
from tkinter import messagebox
from types import SimpleNamespace

from src.atlas import (
    ART,
    COLORS,
    GOLD,
    INK,
    PAPER,
    PLACES,
    center,
    edges,
    ground,
    polygon,
)
from src.game import FORTS, NAMES, Game
from src.gazette import CAPTIONS, Prints, date, dispatch, report

SAVE = Path.home() / "Library/Application Support/Hex Frontiers/campaign.sqlite3"


HINTS = {
    "field": "Open ground",
    "sea": "Embark from a port",
    "wood": "Forest path",
    "town": "Town · recruits 5 plus supplies",
    "hill": "Mountain · stop here, +1 defence, two steps downhill",
    "fort": "Fort · recruits 10 plus supplies",
    "port": "Port · +5 supplies, embark next turn",
}

CONTROLS = [
    (849, 450, 939, 481, "Save", "save"),
    (945, 450, 1035, 481, "Load", "load"),
    (849, 488, 1035, 519, "New campaign", "new"),
    (849, 526, 1035, 557, "Water", "water"),
    (849, 564, 939, 598, "Terrain", "toggle"),
    (945, 564, 1035, 598, "Full [F]", "fullscreen"),
]


class App:
    def __init__(self, root, path=SAVE):
        root.title("Hex Frontiers")
        self.root = root
        self.scale = 1
        self.dx = self.dy = 0
        root.minsize(795, 465)
        root.bind("<f>", lambda e: self.fullscreen())
        root.bind("<F11>", lambda e: self.fullscreen())
        root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))
        self.prints = Prints()
        self.edition = None
        self.pending = None
        self.replay = None
        self.timer = None
        self.last = None
        self.hovered = None
        self.path = path
        self.game = Game()
        self.selected = None
        self.edit = False
        self.c = tk.Canvas(root, width=1060, height=620, bg=INK, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.c.bind("<Configure>", self.resize)
        self.c.bind("<Button-1>", self.click)
        self.c.bind("<Motion>", self.motion)
        self.c.bind("<Leave>", lambda e: self.inspect_tile(None))
        self.c.bind("<Button-2>", self.deselect)
        self.c.bind("<Button-3>", self.deselect)
        root.bind("<space>", lambda e: self.button(900, 200))
        self.draw("Select a red army, then click any highlighted destination.")

    def fullscreen(self):
        self.root.attributes("-fullscreen", not self.root.attributes("-fullscreen"))

    def resize(self, event):
        self.scale = min(event.width / 1060, event.height / 620)
        self.dx = (event.width - 1060 * self.scale) / 2
        self.dy = (event.height - 620 * self.scale) / 2
        self.draw(self.message)

    def label(self, x, y, s, size=14, color=INK, anchor="center"):
        self.c.create_text(
            x,
            y,
            text=s,
            font=("Georgia", round(size * self.scale)),
            fill=color,
            anchor=anchor,
        )

    def terrain(self, p, t):
        x, y = center(p)
        self.c.create_polygon(
            polygon(x, y, 30),
            fill=ground(p, t),
            outline="#b6a57c" if t.land != "sea" else "#71969a",
        )
        if t.troops:
            self.terrain_symbol(x, y, t)
        else:
            ART[t.land](self.c, x, y)

    def terrain_symbol(self, x, y, t):
        symbol = {"hill": "▲", "wood": "♠", "port": "⚓", "sea": "≈"}.get(t.land)
        if symbol:
            self.label(x, y - 16, symbol, 14, INK)

    def marker(self, p, t, lit):
        x, y = center(p)
        if lit:
            self.highlight(x, y, p, t)
        if p in PLACES:
            self.place_name(x, y, PLACES[p], t.land == "fort")
        if t.troops:
            self.counter(x, y, t)

    def place_name(self, x, y, name, capital):
        caption = f"★ {name}" if capital else name
        width = 3 * len(caption) + 3
        self.c.create_rectangle(
            x - width,
            y - 25,
            x + width,
            y - 10,
            fill=INK if capital else "#f7eac8",
            outline=GOLD if capital else "#927044",
        )
        self.label(x, y - 17, caption, 10, GOLD if capital else INK)

    def highlight(self, x, y, p, t):
        stroke = "#ffe46e" if p == self.selected else "#fffbe1"
        if t.troops and t.owner != 0:
            stroke = "#ff976b"
        self.c.create_polygon(polygon(x, y, 26), outline=INK, width=4, fill="")
        self.c.create_polygon(polygon(x, y, 26), outline=stroke, width=2, fill="")
        if not t.troops and t.land in ("field", "sea"):
            self.c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=stroke, outline=INK)

    def counter(self, x, y, t):
        spent = t.owner == 0 and t.moved
        fill = "#726b61" if spent else "#292721"
        border = COLORS[t.owner] if t.owner >= 0 else PAPER
        self.c.create_rectangle(
            x - 21, y - 7, x + 21, y + 17, fill=border, outline=PAPER
        )
        self.ready_marker(x, y, t)
        self.badge(x, y, t, fill, spent)

    def ready_marker(self, x, y, t):
        if t.owner == 0 and not t.moved:
            self.c.create_polygon(
                x - 5,
                y + 18,
                x + 5,
                y + 18,
                x,
                y + 23,
                fill="#a42c19",
                outline="#fff2b0",
            )

    def badge(self, x, y, t, fill, spent):
        self.c.create_rectangle(x - 19, y - 5, x + 19, y + 15, fill=fill, outline=PAPER)
        self.label(x - 9, y + 5, t.troops, 12, "white")
        self.label(x + 9, y + 5, t.morale, 11, "#ffb19a")
        if spent:
            self.label(x, y + 20, "✓", 10, "white")

    def draw(self, msg):
        self.message = msg
        c = self.c
        c.delete("all")
        c.create_rectangle(7, 7, 825, 540, fill="#cfb681", outline=GOLD, width=2)
        c.create_rectangle(11, 11, 821, 536, outline="#735739")
        self.map_layers()
        self.status(msg)
        self.sidebar()
        self.buttons()
        if self.edition:
            self.show_edition()
        c.scale("all", 0, 0, self.scale, self.scale)
        c.move("all", self.dx, self.dy)
        self.hovered = None

    def show_edition(self):
        index, head, story = self.edition
        c = self.c
        c.create_rectangle(142, 46, 690, 500, fill="#453e30", outline=INK)
        c.create_rectangle(136, 40, 684, 494, fill="#efe0bf", outline=INK, width=2)
        c.create_rectangle(143, 47, 677, 487, outline="#8c784d")
        self.label(
            410,
            69,
            "THE FIELD GAZETTE    •    EXTRA    •    " + date(self.game.round).upper(),
            13,
        )
        c.create_line(164, 86, 656, 86, fill=INK, width=2)
        self.photo = self.prints.plate(index, self.scale, 484, 226)
        c.create_image(410, 211, image=self.photo)
        self.label(
            410, 337, f"Roger Fenton   ·   {CAPTIONS[index]}   ·   Crimea, 1855", 11
        )
        self.label(410, 369, head, 24)
        c.create_text(
            410,
            412,
            text=story,
            width=450 * self.scale,
            justify="center",
            font=("Georgia", round(16 * self.scale)),
            fill=INK,
        )
        footer = "RETURN TO THE MAP    ·    CLICK OR SPACE"
        if self.game.result():
            footer = f"{self.game.result().upper()}    ·    MAP {self.game.seed}    ·    TURN {self.game.round}    ·    CLICK TO CLOSE"
        self.label(410, 462, footer, 12, "#8c3826")

    def dismiss(self):
        self.edition = None
        self.draw(self.message)

    def map_layers(self):
        board = self.game.board
        lit = self.game.targets(self.selected, 0) + [self.selected]
        for p, t in board.items():
            self.terrain(p, t)
        for p, t in board.items():
            edges(self.c, board, p, t)
        for p, t in board.items():
            self.marker(p, t, p in lit)
        if self.last:
            self.arrow(*self.last)
        self.warning()

    def warning(self):
        if self.replay or not self.game.threatens_home():
            return
        x, y = center(FORTS[0])
        self.c.create_polygon(polygon(x, y, 29), outline="#a02119", width=4, fill="")
        self.c.create_rectangle(16, 12, 220, 35, fill="#942c22", outline=PAPER)
        self.label(118, 23, "ALDEN IN ENEMY REACH", 12, "#fff4cf")

    def arrow(self, i, p, q):
        x, y = center(p)
        a, b = center(q)
        self.c.create_line(
            x,
            y,
            x + 0.72 * (a - x),
            y + 0.72 * (b - y),
            fill=COLORS[i],
            width=4,
            arrow="last",
            arrowshape=(10, 13, 6),
        )
        self.c.create_polygon(polygon(a, b, 27), outline=COLORS[i], width=3, fill="")

    def status(self, msg):
        self.label(20, 565, self.game.result() or msg, 16, PAPER, "w")
        self.label(
            20,
            594,
            "White · troops    Coral · morale    Mountains · stop on entry, +1 defence    Take all forts",
            13,
            "#c7c5aa",
            "w",
        )
        self.label(811, 565, f"№ {self.game.seed}", 13, GOLD, "e")
        self.c.create_rectangle(688, 581, 812, 611, outline=GOLD)
        self.label(750, 596, "War council", 14, GOLD)

    def sidebar(self):
        g = self.game
        self.label(942, 27, "Hex Frontiers", 25, PAPER)
        self.c.create_line(849, 49, 1035, 49, fill="#967d50")
        self.label(
            942, 65, f"TURN  {g.round}      ◇      {date(g.round).upper()}", 12, GOLD
        )
        for i, name in enumerate(NAMES):
            self.banner(i, name)
        self.press()

    def banner(self, i, name):
        y = 91 + 24 * i
        c = self.c
        c.create_polygon(
            853,
            y - 7,
            867,
            y - 7,
            867,
            y + 3,
            860,
            y + 9,
            853,
            y + 3,
            fill=COLORS[i],
            outline=PAPER,
        )
        self.label(878, y, name + self.affiliation(i), 14, PAPER, "w")
        troops = sum(t.troops for t in self.game.board.values() if t.owner == i)
        self.label(1031, y, troops if self.game.alive(i) else "—", 14, PAPER, "e")

    def affiliation(self, i):
        if i == 0:
            return "  ·  You"
        if self.game.protected(0, i) and self.game.alive(i):
            return f"  ·  Pact {self.game.until - self.game.round}"
        return ""

    def press(self):
        c = self.c
        c.create_rectangle(
            845, 233, 1039, 440, fill="#f3e3be", outline="#ac8951", width=2
        )
        self.label(942, 249, "The Field Gazette", 17)
        self.label(1024, 249, "↗", 12)
        c.create_line(856, 261, 1028, 261, fill=INK)
        index, head, story = dispatch(self.game)
        self.plate = self.prints.plate(index, self.scale)
        c.create_image(942, 312, image=self.plate)
        self.label(942, 372, head, 13)
        c.create_text(
            942,
            407,
            text=story,
            width=174 * self.scale,
            justify="center",
            font=("Georgia", round(11 * self.scale)),
            fill=INK,
        )

    def buttons(self):
        self.c.create_rectangle(847, 184, 1037, 222, fill=GOLD, outline=PAPER)
        self.label(942, 203, self.turn_label(), 15)
        for x, y, a, b, text, action in CONTROLS:
            self.c.create_rectangle(x, y, a, b, fill="#2c3b38", outline="#947f58")
            self.label((x + a) / 2, (y + b) / 2, self.caption(text, action), 14, PAPER)

    def caption(self, text, action):
        if action == "water":
            return f"New map  ·  {self.next_water():.0%} water"
        if action == "toggle" and self.edit:
            return "Done"
        return text

    def turn_label(self):
        if self.replay:
            return "Skip rival moves"
        if self.game.result():
            return "Play again"
        n = self.game.available()
        return "End turn    [Space]" if not n else f"End turn   ·   {n} left"

    def logical(self, event):
        return SimpleNamespace(
            x=(event.x - self.dx) / self.scale, y=(event.y - self.dy) / self.scale
        )

    def hit(self, event):
        p = min(self.game.board, key=lambda q: self.distance(q, event))
        if self.distance(p, event) < 30**2:
            return p
        return None

    def click(self, event):
        if self.edition:
            self.dismiss()
            return
        event = self.logical(event)
        if 688 <= event.x <= 812 and 581 <= event.y <= 611:
            self.council()
            return
        if event.x >= 845:
            self.button(event.x, event.y)
            return
        self.map_click(event)

    def map_click(self, event):
        p = self.hit(event)
        if p and not self.replay:
            self.play(p)

    def council(self):
        if self.replay or self.game.result():
            return
        dialog = tk.Toplevel(self.root, bg=INK)
        dialog.title("War council")
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(
            dialog, text="War council", font=("Georgia", 24), bg=INK, fg=GOLD
        ).pack(pady=12)
        tk.Label(
            dialog,
            text="One speech and one pact per campaign. Neither costs an order.",
            bg=INK,
            fg=PAPER,
        ).pack(padx=18, pady=8)
        self.decisions(dialog)
        tk.Button(dialog, text="Return to map", command=dialog.destroy).pack(pady=12)

    def decisions(self, dialog):
        g = self.game
        if not g.speech_used:
            tk.Button(
                dialog,
                text="Give a speech  ·  Maximise morale",
                command=lambda: self.decide(dialog, 0),
            ).pack(pady=6)
        if g.until:
            text = (
                f"{NAMES[g.ally]} pact ends at turn {g.until}"
                if g.round < g.until
                else "Pact expired"
            )
            tk.Label(dialog, text=text, bg=INK, fg=PAPER).pack(pady=6)
            return
        self.treaties(dialog)

    def treaties(self, dialog):
        for i in range(1, 4):
            if self.game.alive(i):
                tk.Button(
                    dialog,
                    text=f"Four turns of peace with {NAMES[i]}",
                    command=lambda i=i: self.decide(dialog, i),
                ).pack(pady=4)

    def decide(self, dialog, i):
        dialog.destroy()
        if i:
            self.game.pact(i)
            news = (
                5,
                "A pact with " + NAMES[i],
                f"Four turns of peace. Both sides have asked for the exact hour it expires. Hostilities may resume on turn {self.game.until}.",
            )
        else:
            self.game.speech()
            news = (
                0,
                "The great address",
                "Morale is at its peak. The general has promised never to speak again.",
            )
        self.edition = self.game.news = news
        self.selected = None
        self.draw("Council adjourned.")

    def deselect(self, event):
        self.selected = None
        self.draw("Selection cleared.")

    def motion(self, event):
        pos = self.logical(event)
        p = self.hit(pos)
        if self.edition or self.replay:
            return
        self.inspect_tile(p)

    def inspect_tile(self, p):
        if p == self.hovered:
            return
        self.hovered = p
        self.c.delete("hint")
        if p and not self.game.result():
            self.hint(p)

    def hint(self, p):
        t = self.game.board[p]
        x, y = center(p)
        points = [
            (a * self.scale + self.dx, b * self.scale + self.dy)
            for a, b in polygon(x, y, 28)
        ]
        self.c.create_polygon(points, fill="", outline="#fff6cb", width=2, tags="hint")

        def xy(x, y):
            return self.dx + x * self.scale, self.dy + y * self.scale

        self.c.create_rectangle(
            *xy(14, 549), *xy(755, 581), fill=INK, outline="", tags="hint"
        )
        self.c.create_text(
            *xy(20, 565),
            anchor="w",
            text=self.description(p, t),
            font=("Georgia", round(15 * self.scale)),
            fill=PAPER,
            tags="hint",
        )

    def description(self, p, t):
        if p in self.game.targets(self.selected, 0):
            return self.preview(p, t)
        owner = NAMES[t.owner] if t.owner >= 0 else "Neutral"
        title = PLACES.get(p, t.land.title())
        if t.troops:
            return f"{title}   ·   {owner}   ·   {t.troops} troops + {t.morale} morale   ·   Defence {t.defense()}"
        return f"{title}   ·   {owner}   ·   " + HINTS[t.land]

    def preview(self, p, t):
        a = self.game.board[self.selected]
        if not t.troops:
            return (
                f"March {a.troops} troops to {PLACES.get(p, t.land)}   ·   "
                + HINTS[t.land]
            )
        if t.owner == 0:
            troops, rest, morale = t.merge_plan(a, self.game.morale_floor(0))
            return f"Merge   ·   {troops} troops, {min(troops, morale)} morale   ·   {rest} left at origin"
        power = a.troops + a.morale
        verdict = "Capture" if power > t.defense() else "Defender holds"
        return f"Attack {power}    vs    defence {t.defense()}     ·     {verdict}"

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
        target = g.board[p]
        battle = target.troops > 0 and target.owner != 0
        old = target.owner
        if g.move(self.selected, p):
            self.update_news(p, battle, old)
            self.special_edition()
            self.selected = None
            self.draw(self.next_order())
            return
        if self.selected == p:
            self.selected = None
            self.draw("Selection cleared.")
            return
        if g.targets(p, 0):
            self.selected = p
            self.draw(
                "Click a marked hex. Orange marks an attack. Each army moves once."
            )
            return
        self.draw(self.next_order())

    def next_order(self):
        g = self.game
        if not g.available():
            return "All available armies have moved. Choose End turn."
        if self.selected:
            return "Out of reach. Choose a marked hex."
        return "Select another red army. Grey counters have already moved."

    def change(self, p):
        t = self.game.board[p]
        cycle = {"field": "wood", "wood": "hill", "hill": "sea", "sea": "field"}
        if t.owner == -1 and t.land in cycle:
            t.land = cycle[t.land]
            if t.land == "sea" and not self.game.connected():
                t.land = "field"
                self.draw("Sea skipped to keep towns and forts connected.")
                return
        self.game.update_ports()
        self.draw("Editing • Click neutral terrain to cycle. Ports follow the coast.")

    def button(self, x, y):
        if self.edition:
            self.dismiss()
            return
        if 847 <= x <= 1037 and 184 <= y <= 222:
            self.turn_button()
            return
        if self.replay:
            return
        self.side_click(x, y)

    def side_click(self, x, y):
        if 845 <= x <= 1039 and 233 <= y <= 440:
            self.edition = dispatch(self.game)
            self.draw(self.message)
            return
        self.toolbar(x, y)

    def toolbar(self, x, y):
        for left, top, right, bottom, _, action in CONTROLS:
            if left <= x <= right and top <= y <= bottom:
                self.act(action)

    def act(self, action):
        self.selected = None
        msg = getattr(self, action)()
        self.draw(msg or self.message)

    def turn_button(self):
        if self.replay:
            self.skip()
        elif self.game.result():
            self.act("new")
        else:
            self.end()

    def end(self):
        self.edit = False
        self.selected = None
        self.game.news = None
        self.replay = self.game.rivals()
        self.step()

    def step(self):
        move = next(self.replay, None)
        if move is None:
            self.complete()
            return
        i, p, q, battle, old = move
        self.last = i, p, q
        self.update_news(q, battle, old)
        destination = PLACES.get(q, self.game.board[q].land)
        action = "Battle at" if battle else "March to"
        self.draw(f"{NAMES[i]}    ·    {action} {destination}")
        self.timer = self.root.after(240, self.step)

    def update_news(self, q, battle, old):
        t = self.game.board[q]
        if old == t.owner and not battle:
            return
        self.record_article(q, t, battle, old)

    def record_article(self, q, t, battle, old):
        article = self.liberation() or report(q, t, t.owner, battle, old)
        if article:
            self.game.news = article
        if old != t.owner and t.land == "fort":
            self.pending = article

    def liberation(self):
        if not self.game.freed:
            return None
        places = " and ".join(PLACES[FORTS[j]] for j in self.game.freed)
        return (
            5,
            "Independence!",
            f"Free again: {places}. Each capital raises 99 troops. The flags were still in the attic.",
        )

    def special_edition(self):
        if self.game.result():
            self.edition = dispatch(self.game)
        elif self.pending:
            self.edition = self.pending
        self.pending = None

    def skip(self):
        self.root.after_cancel(self.timer)
        for _, p, q, battle, old in self.replay:
            self.update_news(q, battle, old)
        self.complete()

    def complete(self):
        self.last = self.replay = self.timer = None
        self.special_edition()
        self.draw("Your turn. Select a red army to see its range.")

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

    def next_water(self):
        return {0.15: 0.35, 0.35: 0.0, 0.0: 0.15}[self.game.water]

    def water(self):
        return self.new(self.next_water())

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
