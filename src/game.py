import sqlite3
from contextlib import closing
from dataclasses import astuple, dataclass
from random import Random

FORTS = ((1, 1), (13, 9), (13, 1), (1, 9))
TOWNS = ((4, 3), (10, 7), (4, 7), (10, 3), (7, 5))
NAMES = ("Albion", "Vesper", "Orra", "Sable")


@dataclass
class Tile:
    land: str
    owner: int = -1
    troops: int = 0

    def recruiting(self):
        return self.land in ("fort", "town") and self.troops < 12

    def defense(self):
        return self.troops + int(self.land == "hill" and self.troops > 0)


def neighbors(p):
    x, y = p
    left = x - 1 + y % 2
    return [
        (x - 1, y),
        (x + 1, y),
        (left, y - 1),
        (left + 1, y - 1),
        (left, y + 1),
        (left + 1, y + 1),
    ]


def terrain(rng, water):
    n = rng.random()
    if n < water:
        return "sea"
    return rng.choice(["field", "field", "field", "wood", "hill"])


class Game:
    def __init__(self, seed=1784, water=0.15):
        self.seed, self.water = seed, water
        self.round, self.actions = 1, 5
        rng = Random(seed)
        self.board = {
            (x, y): Tile(terrain(rng, water)) for y in range(11) for x in range(15)
        }
        # Offene Wege verbinden alle Festungen und Marktstädte.
        for x, y in self.board:
            if x in (4, 7, 10) or y in (1, 9):
                self.board[x, y] = Tile("field")
        self.settle()

    def settle(self):
        for i, p in enumerate(FORTS):
            self.board[p] = Tile("fort", i, 14)
            self.board[p[0], p[1] + (1 if p[1] == 1 else -1)] = Tile("field", i, 6)
        for p in TOWNS:
            self.board[p] = Tile("town", -1, 3)

    def alive(self, i):
        return self.board[FORTS[i]].owner == i

    def result(self):
        if not self.alive(0):
            return "Defeat"
        if not any(self.alive(i) for i in range(1, 4)):
            return "Victory"
        return ""

    def targets(self, p, i):
        t = self.board.get(p)
        if not t or t.owner != i or t.troops < 2:
            return []
        return self.routes(p)

    def routes(self, p):
        return [
            q for q in neighbors(p) if q in self.board and self.board[q].land != "sea"
        ]

    def move(self, p, q, i=0):
        if not self.actions or self.result() or q not in self.targets(p, i):
            return False
        a, b = self.board[p], self.board[q]
        force = a.troops - 1
        a.troops = 1
        self.actions -= 1
        if b.owner == i:
            b.troops += force
        else:
            self.attack(q, i, force)
        return True

    def attack(self, q, i, force):
        t = self.board[q]
        defense = t.defense()
        if force <= defense:
            t.troops = max(1, defense - force)
            return
        old = t.owner
        t.owner, t.troops = i, force - defense
        if old >= 0 and q == FORTS[old]:
            self.eliminate(old)

    def eliminate(self, old):
        for tile in self.board.values():
            if tile.owner == old:
                tile.owner = -1

    def begin(self, i):
        self.actions = 5
        for t in self.board.values():
            if t.owner == i and t.recruiting():
                t.troops += {"fort": 5, "town": 3}.get(t.land, 0)

    def distances(self, origins):
        # Breitensuche berücksichtigt die tatsächlichen Landwege auf dem Hexraster.
        queue = list(origins)
        steps = dict.fromkeys(queue, 0)
        for point in queue:
            for dest in self.routes(point):
                if dest not in steps:
                    steps[dest] = steps[point] + 1
                    queue.append(dest)
        return steps

    def connected(self):
        return set(FORTS + TOWNS).issubset(self.distances([FORTS[0]]))

    def approach(self, i):
        goals = [f for j, f in enumerate(FORTS) if j != i and self.alive(j)]
        return self.distances(goals)

    def options(self, i, visited):
        steps = self.approach(i)
        for p, t in self.board.items():
            if t.owner == i and p in steps:
                yield from self.advance(p, i, visited, steps)

    def advance(self, p, i, visited, steps):
        if self.board[p].recruiting():
            return
        for q in self.targets(p, i):
            if q not in visited and steps[q] < steps[p]:
                score = self.priority(p, q, i, steps[q])
                if score > 0:
                    yield score, p, q

    def priority(self, p, q, i, distance):
        t = self.board[q]
        force = self.board[p].troops - 1
        score = 30 + force * 2 - distance
        if t.owner == i:
            return score + min(t.troops, 8)
        if force <= t.defense():
            return 0
        return score + {"fort": 70, "town": 20}.get(t.land, 0) - min(t.troops, 10)

    def computer(self, i):
        self.begin(i)
        visited = set()
        while self.actions and not self.result():
            choice = max(self.options(i, visited), default=None)
            if not choice:
                break
            _, p, q = choice
            visited.add(p)
            self.move(p, q, i)

    def end_turn(self):
        for i in range(1, 4):
            if self.alive(i) and not self.result():
                self.computer(i)
        if not self.result():
            self.round += 1
            self.begin(0)

    def save(self, path):
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS campaign(seed, water, turn, actions)"
            )
            db.execute("CREATE TABLE IF NOT EXISTS tiles(x,y,land,owner,troops)")
            db.execute("DELETE FROM campaign")
            db.execute("DELETE FROM tiles")
            db.execute(
                "INSERT INTO campaign VALUES(?,?,?,?)",
                (self.seed, self.water, self.round, self.actions),
            )
            db.executemany(
                "INSERT INTO tiles VALUES(?,?,?,?,?)",
                [(*p, *astuple(t)) for p, t in self.board.items()],
            )

    @classmethod
    def load(cls, path):
        with closing(sqlite3.connect(path)) as db:
            seed, water, turn, actions = db.execute("SELECT * FROM campaign").fetchone()
            game = cls(seed, water)
            game.round, game.actions = turn, actions
            game.board = {
                (x, y): Tile(*data) for x, y, *data in db.execute("SELECT * FROM tiles")
            }
            return game
