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

    morale: int = 0
    moved: bool = False

    def can_cross(self, origin):
        if self.troops or self.land not in ("field", "wood", "sea"):
            return False
        return origin != "sea" or self.land == "sea"

    def defense(self):
        return self.troops + self.morale + int(self.land == "hill" and self.troops > 0)

    def merge_plan(self, army, floor):
        total = self.troops + army.troops
        weighted = self.morale * self.troops + army.morale * army.troops
        average = max(floor, round(weighted / total))
        return min(99, total), max(0, total - 99), average

    def merge(self, army, floor=0):
        self.troops, army.troops, average = self.merge_plan(army, floor)
        self.morale = min(self.troops, average)
        self.moved = True
        army.morale = min(army.troops, average)

    def recruit(self, amount):
        if not self.troops:
            self.morale = min(amount, 50)
        self.troops = min(99, self.troops + amount)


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


def terrain(rng):
    return rng.choice(["field", "field", "field", "wood", "hill"])


def shore_points(p):
    # Freie Startgebiete halten die ersten Züge aller vier Reiche gleichwertig.
    return p not in FORTS + TOWNS and not set(neighbors(p)).intersection(FORTS)


class Game:
    def __init__(self, seed=1784, water=0.15):
        self.news = None
        self.overlords = {}
        self.freed = ()
        self.speech_used = False
        self.ally = -1
        self.until = 0
        self.seed, self.water = seed, water
        self.round, self.actions = 1, 5
        rng = Random(seed)
        self.board = {(x, y): Tile(terrain(rng)) for y in range(11) for x in range(15)}
        for x in range(1, 14):
            self.board[x, 1].land = self.board[x, 9].land = "field"
        self.seas(rng, round(len(self.board) * water))
        self.settle()

    def seas(self, rng, count):
        candidates = {p for p in self.board if shore_points(p)}
        seeds = rng.sample(sorted(candidates), 3)
        for start in seeds:
            self.grow(
                rng, start, candidates, count // 3 + int(count % 3 > seeds.index(start))
            )

    def grow(self, rng, start, candidates, amount):
        fringe = {start}
        while amount and candidates:
            point = rng.choice(sorted(fringe & candidates or candidates))
            candidates.remove(point)
            self.board[point].land = "sea"
            if self.connected():
                fringe.update(neighbors(point))
                amount -= 1
            else:
                self.board[point].land = "field"

    def settle(self):
        for i, p in enumerate(FORTS):
            self.board[p] = Tile("fort", i, 16, 5)
            for q in self.routes(p):
                self.board[q].owner = i
        for p in TOWNS:
            self.board[p] = Tile("town")
        self.place_ports()

    def place_ports(self):
        ports = self.ports()
        for p, t in self.board.items():
            if t.land != "sea" or ports.intersection(neighbors(p)):
                continue
            coast = self.coast(p)
            if coast and not ports.intersection(neighbors(coast[0])):
                self.board[coast[0]].land = "port"
                ports.add(coast[0])

    def ports(self):
        return {p for p, t in self.board.items() if t.land == "port"}

    def coast(self, p):
        return [q for q in self.routes(p) if self.board[q].land == "field"]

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
        if not t or t.owner != i or not t.troops or t.moved:
            return []
        return self.permitted(p, t)

    def permitted(self, p, t):
        return sorted(
            q
            for q in self.reach(p, t)
            if not self.protected(t.owner, self.board[q].owner)
        )

    def adjacent(self, p):
        return [q for q in neighbors(p) if q in self.board]

    def reach(self, p, t):
        direct = self.adjacent(p) if t.land in ("sea", "port") else self.routes(p)
        legal = {q for q in direct if self.accepts(q, t.owner)}
        for mid in direct:
            legal.update(self.second_step(mid, t))
        legal.discard(p)
        return legal

    def accepts(self, q, i):
        t = self.board[q]
        return t.owner != i or t.troops < 99

    def second_step(self, mid, origin):
        via = self.board[mid]
        if not via.can_cross(origin.land):
            return []
        return [q for q in self.adjacent(mid) if self.endpoint(q, via.land, origin)]

    def endpoint(self, q, via, origin):
        tile = self.board[q]
        if tile.troops and tile.owner == origin.owner:
            return False
        return self.terrain_allows(origin.land, via, tile.land)

    def terrain_allows(self, origin, via, destination):
        if origin == "hill" and destination == "hill":
            return False
        return origin == "sea" or (via == "sea") == (destination == "sea")

    def routes(self, p):
        return [
            q for q in neighbors(p) if q in self.board and self.board[q].land != "sea"
        ]

    def speech(self):
        if self.speech_used or self.result():
            return False
        for t in self.board.values():
            if t.owner == 0:
                t.morale = t.troops
        self.speech_used = True
        return True

    def pact(self, i):
        if self.until or i not in (1, 2, 3) or self.result() or not self.alive(i):
            return False
        self.ally = i
        self.until = self.round + 4
        return True

    def protected(self, i, j):
        return self.round < self.until and {i, j} == {0, self.ally}

    def threatens_home(self):
        if self.result():
            return False
        return any(self.threat(p, t) for p, t in self.board.items())

    def threat(self, p, t):
        if t.owner <= 0 or not t.troops or self.protected(0, t.owner):
            return False
        return FORTS[0] in self.reach(p, t)

    def update_ports(self):
        for pos, t in self.board.items():
            if t.land == "port" and not self.near_water(pos):
                t.land = "field"
        self.place_ports()

    def near_water(self, p):
        return any(self.board[q].land == "sea" for q in self.adjacent(p))

    def available(self):
        if self.result():
            return 0
        count = sum(bool(self.targets(p, 0)) for p in self.board)
        return min(count, self.actions)

    def move(self, p, q, i=0):
        if not self.actions or self.result() or q not in self.targets(p, i):
            return False
        self.freed = ()
        a, b = self.board[p], self.board[q]
        self.actions -= 1
        if b.owner == i and b.troops:
            b.merge(a, self.morale_floor(i))
        else:
            self.arrive(q, i, a)
        self.clear_sea(a)
        return True

    def morale_floor(self, i):
        return sum(t.troops for t in self.board.values() if t.owner == i) // 50

    def clear_sea(self, a):
        if a.land == "sea" and not a.troops:
            a.owner = -1

    def arrive(self, q, i, army):
        t = self.board[q]
        force, morale = army.troops, army.morale
        army.troops = army.morale = 0
        if t.troops:
            self.attack(q, i, force + morale, morale)
            return
        old = t.owner
        t.troops, t.morale = force, morale
        self.occupy(q, i)
        if t.land != "sea":
            self.annex(q, i)
            if old != i:
                self.reward(t)

    def annex(self, q, i):
        for pos in self.routes(q):
            t = self.board[pos]
            if self.protected(i, t.owner):
                continue
            if not t.troops and t.land in ("field", "hill", "wood"):
                t.owner = i

    def reward(self, t):
        gain, others = {"port": (10, 5), "town": (20, 10), "fort": (80, 50)}.get(
            t.land, (1, 0)
        )
        for unit in self.board.values():
            if unit.owner == t.owner:
                bonus = gain if unit is t else others
                unit.morale = min(unit.troops, unit.morale + bonus)

    def attack(self, q, i, force, morale=0):
        t = self.board[q]
        defense = t.defense()
        if force <= defense:
            t.troops = min(99, max(1, defense - force))
            t.morale = min(t.troops, t.morale)
            return
        t.troops = min(99, force - defense)
        t.morale = min(t.troops, morale)
        self.occupy(q, i)
        self.reward(t)

    def occupy(self, q, i):
        t = self.board[q]
        old = t.owner
        t.owner, t.moved = i, True
        if old >= 0 and q == FORTS[old]:
            self.conquer(old, i)

    def provinces(self, empire):
        return tuple(j for j, ruler in self.overlords.items() if ruler == empire)

    def conquer(self, old, i):
        # Die Zuordnung bleibt auch bei einem späteren Besitzerwechsel der Festung bestehen.
        self.freed = self.provinces(old)
        for j in self.freed:
            self.board[FORTS[j]] = Tile("fort", j, 99, 99)
            del self.overlords[j]
        self.overlords[old] = i
        for tile in self.board.values():
            if tile.owner == old:
                tile.owner = -1 if tile.land == "sea" else i
                tile.troops = tile.morale = 0
                tile.moved = False

    def begin(self, i):
        self.actions = 5
        for t in self.board.values():
            if t.owner == i:
                t.moved = False

    def finish(self, i):
        owned = [t for t in self.board.values() if t.owner == i]
        self.rest(owned)
        self.supply(owned)

    def supply(self, owned):
        sites = [t for t in owned if t.land in ("fort", "town")]
        sites.sort(key=lambda t: t.land != "fort")
        pool = sum({"port": 5, "sea": 0}.get(t.land, 1) for t in owned) - len(sites)
        share, extra = divmod(pool, len(sites) or 1)
        self.distribute(sites, share, extra)

    def distribute(self, sites, share, extra):
        for n, t in enumerate(sites):
            t.recruit((10 if t.land == "fort" else 5) + share + int(n < extra))

    def rest(self, owned):
        floor = sum(t.troops for t in owned) // 50
        for t in owned:
            t.morale = min(t.troops, max(floor, t.morale - int(not t.moved)))

    def distances(self, origins, routes=None):
        if routes is None:
            routes = self.routes
        # Breitensuche berücksichtigt die tatsächlichen Landwege auf dem Hexraster.
        queue = list(origins)
        steps = dict.fromkeys(queue, 0)
        for point in queue:
            for dest in routes(point):
                if dest not in steps:
                    steps[dest] = steps[point] + 1
                    queue.append(dest)
        return steps

    def connected(self):
        return set(FORTS + TOWNS).issubset(self.distances([FORTS[0]]))

    def approach(self, i):
        goals = [
            f
            for j, f in enumerate(FORTS)
            if j != i and self.alive(j) and not self.protected(i, j)
        ]
        return self.distances(goals, self.predecessors)

    def predecessors(self, p):
        if self.board[p].land != "sea":
            return self.adjacent(p)
        return [q for q in self.adjacent(p) if self.board[q].land in ("sea", "port")]

    def options(self, i, visited):
        steps = self.approach(i)
        for p, t in self.board.items():
            if t.owner == i and p in steps:
                yield from self.advance(p, i, visited, steps)

    def advance(self, p, i, visited, steps):
        if not self.board[p].troops:
            return
        for q in self.targets(p, i):
            if q not in visited and steps.get(q, 999) < steps[p]:
                score = self.priority(p, q, i, steps[q])
                if score > 0:
                    yield score, p, q

    def priority(self, p, q, i, distance):
        t = self.board[q]
        force = self.board[p].troops + self.board[p].morale
        score = 30 + force * 2 - distance * 3
        if t.owner == i:
            return score + min(t.troops, 8)
        if force <= t.defense():
            return self.siege(t, force)
        return score + {"fort": 70, "town": 20}.get(t.land, 0) - min(t.troops, 10)

    def siege(self, t, force):
        # Eine befreite Hauptstadt mit 99/99 kann nur in mehreren Angriffen fallen.
        if t.land == "fort" and force > t.morale + 10:
            return force
        return 0

    def computer(self, i):
        self.begin(i)
        visited = set()
        while self.actions and not self.result():
            choice = max(self.options(i, visited), default=None)
            if not choice:
                break
            _, p, q = choice
            visited.add(p)
            battle = self.board[q].troops > 0 and self.board[q].owner != i
            old = self.board[q].owner
            self.move(p, q, i)
            yield i, p, q, battle, old

        self.finish(i)

    def end_turn(self):
        for _ in self.rivals():
            pass

    def rivals(self):
        if self.result():
            return
        self.finish(0)
        for i in range(1, 4):
            if self.alive(i) and not self.result():
                yield from self.computer(i)
        if not self.result():
            self.round += 1
            self.begin(0)

    def save(self, path):
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS campaign(seed, water, turn, actions)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS tiles(x,y,land,owner,troops,morale,moved)"
            )
            if len(db.execute("PRAGMA table_info(tiles)").fetchall()) == 5:
                db.execute("ALTER TABLE tiles ADD COLUMN morale DEFAULT 0")
                db.execute("ALTER TABLE tiles ADD COLUMN moved DEFAULT 0")
            db.execute(
                "CREATE TABLE IF NOT EXISTS council(speech, ally, expiry, plate, headline, story)"
            )
            db.execute("DELETE FROM council")
            db.execute(
                "INSERT INTO council VALUES(?,?,?,?,?,?)",
                (
                    self.speech_used,
                    self.ally,
                    self.until,
                    *(self.news or (None, None, None)),
                ),
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS provinces(country PRIMARY KEY, empire)"
            )
            db.execute("DELETE FROM provinces")
            db.executemany("INSERT INTO provinces VALUES(?,?)", self.overlords.items())
            db.execute("DELETE FROM campaign")
            db.execute("DELETE FROM tiles")
            db.execute(
                "INSERT INTO campaign VALUES(?,?,?,?)",
                (self.seed, self.water, self.round, self.actions),
            )
            db.executemany(
                "INSERT INTO tiles VALUES(?,?,?,?,?,?,?)",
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
            game.restore_provinces(db)
            if db.execute("PRAGMA table_info(council)").fetchall():
                game.speech_used, game.ally, game.until, plate, head, story = (
                    db.execute("SELECT * FROM council").fetchone()
                )
                if plate is not None:
                    game.news = (plate, head, story)
            return game

    def restore_provinces(self, db):
        if db.execute("PRAGMA table_info(provinces)").fetchall():
            self.overlords = dict(db.execute("SELECT country,empire FROM provinces"))
            return
        for j, p in enumerate(FORTS):
            owner = self.board[p].owner
            if owner >= 0 and owner != j:
                self.overlords[j] = owner
