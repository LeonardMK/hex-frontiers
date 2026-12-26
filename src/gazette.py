"""The field edition. All places and dispatches are fictional."""

from pathlib import Path

from PIL import Image, ImageOps, ImageTk

from src.atlas import PLACES
from src.game import NAMES

SEASONS = ("Spring", "Summer", "Autumn", "Winter")
PAGES = (
    (
        0,
        "A short campaign",
        "The Ministry promises a short war. It has ordered twelve years of ink.",
    ),
    (
        2,
        "Markets reopen",
        "Bread costs twice as much. The baker blames the change of flags.",
    ),
    (
        3,
        "The guns speak",
        "Our correspondent counted seven shots and six official versions.",
    ),
    (
        4,
        "Winter quarters",
        "The boots are due in April. The feet have been asked to wait.",
    ),
    (
        0,
        "A matter of scale",
        "The frontier has advanced an inch. A larger map is on order.",
    ),
    (1, "Naval estimates", "The admiral requests a second ship so the fleet can meet."),
    (
        5,
        "Honours bestowed",
        "The cavalry has received medals. The horses would have preferred oats.",
    ),
    (
        4,
        "Field hospital",
        "The surgeon reports a shortage of everything except patients.",
    ),
    (
        2,
        "The census",
        "The census is complete. Anyone still marching will be counted next year.",
    ),
    (
        0,
        "A secret order",
        "The plan is so secret that even the army has yet to hear it.",
    ),
    (
        3,
        "A quiet sector",
        "No cannon fire since dawn. Both sides are looking for the matches.",
    ),
    (
        4,
        "The long march",
        "A fresh pair of socks has reached the front. A lottery will be held.",
    ),
)


def date(turn):
    return f"{SEASONS[(turn - 1) % 4]}  {1855 + (turn - 1) // 4}"


def dispatch(game):
    if game.result() == "Victory":
        return (
            5,
            "Peace at last",
            "The treaty is signed. The mapmakers have been called back from leave.",
        )
    if game.result() == "Defeat":
        return (
            3,
            "Alden has fallen",
            "The cabinet left by the back gate. It calls this a change of address.",
        )
    return game.news or PAGES[(game.round - 1) % len(PAGES)]


def report(p, t, side, battle, old):
    if battle and old == side:
        return (
            3,
            "The line holds",
            f"{NAMES[side]} repels an attack. The trenches are now listed as permanent residences.",
        )

    return field_report(p, t, side, battle)


def field_report(p, t, side, battle):
    name = PLACES.get(p, "The harbour")
    if t.land == "fort":
        return (
            5,
            f"{name} falls",
            f"{NAMES[side]} takes the keys. The old governor has taken the silver.",
        )
    if t.land == "town":
        return (
            2,
            f"{name} changes hands",
            f"{NAMES[side]} marches in. The mayor turns his coat inside out.",
        )
    if battle:
        return (
            3,
            "Smoke on the ridge",
            f"{NAMES[side]} holds the field. Headquarters claims it was always the plan.",
        )
    if t.land == "port":
        return (
            1,
            "A new anchorage",
            f"{NAMES[side]} takes the docks. Customs arrived before the navy.",
        )
    return None


PHOTOS = ("officers", "harbor", "soldiers", "valley", "soldiers", "hussars")
CAPTIONS = (
    "57th Regiment",
    "Balaklava harbour",
    "French and British soldiers",
    "Valley of the Shadow of Death",
    "French and British soldiers",
    "8th Hussars",
)


class Prints:
    def __init__(self):
        self.cache = {}

    def plate(self, index, scale, width=172, height=91):
        size = round(width * scale), round(height * scale)
        key = PHOTOS[index], size
        if key not in self.cache:
            path = Path(__file__).with_name("assets") / (PHOTOS[index] + ".jpg")
            with Image.open(path) as source:
                image = ImageOps.fit(source, size, method=Image.Resampling.LANCZOS)
            if len(self.cache) > 15:
                self.cache.clear()
            self.cache[key] = ImageTk.PhotoImage(image)
        return self.cache[key]
