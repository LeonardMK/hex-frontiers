import tkinter as tk
from types import SimpleNamespace

import pytest

from src.app import App, center
from src.game import FORTS, Game, Tile


def test_campaign():
    g = Game()
    assert not g.move((1, 1), (4, 1))
    assert g.move((1, 1), (3, 1))
    assert [g.board[x, 1].troops for x in range(1, 4)] == [0, 0, 16]
    assert not g.move((3, 1), (4, 1))
    assert g.actions == 4
    g.end_turn()
    assert g.targets((3, 1), 0)
    g.actions = 0
    assert not g.move((3, 1), (4, 1))
    for p in FORTS[1:]:
        g.attack(p, 0, 200)
    assert g.result() == "Victory"


def test_idle_defeat():
    g = Game()
    for _ in range(40):
        g.end_turn()
    assert g.result() == "Defeat"


def test_window(tmp_path, monkeypatch):
    monkeypatch.setattr("src.app.messagebox.askyesno", lambda *_: True)
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "test.sqlite3")
        app.button(900, 580)
        app.play((0, 0))
        app.button(900, 580)
        for p in [(1, 1), (2, 1)]:
            x, y = center(p)
            app.click(SimpleNamespace(x=x, y=y))
        assert app.game.actions == 4
        app.button(900, 464)
        saved = app.game.board.copy()
        app.button(900, 540)
        assert app.game.water == 0.35
        app.button(990, 465)
        assert app.game.board == saved
        app.click(SimpleNamespace(x=900, y=200))
        assert app.replay
        app.button(900, 200)
        assert app.game.round == 2
        root.update()
    finally:
        root.destroy()


@pytest.mark.parametrize(
    "seed,water,outcome",
    [(1784, 0.35, "Victory"), (1784, 0.15, "Victory"), (0, 0.15, "Defeat")],
)
def test_play_through_window(tmp_path, seed, water, outcome):
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "replay.sqlite3")
        app.game = Game(seed, water)
        app.draw("Ready")
        for _ in range(60):
            if app.edition:
                app.dismiss()
            g = app.game
            used = set()
            while g.actions and not g.result():
                choice = max(g.options(0, used), default=None)
                if choice is None:
                    break
                _, start, end = choice
                used.add(start)
                before = g.actions
                for pos in (start, end):
                    x, y = center(pos)
                    app.click(SimpleNamespace(x=x, y=y))
                if app.edition:
                    app.dismiss()
                assert g.actions == before - 1
            if g.result():
                break
            app.button(900, 200)
            if app.replay:
                app.button(900, 200)
        assert app.game.result() == outcome
        assert any(
            app.c.itemcget(item, "text") == outcome
            for item in app.c.find_all()
            if app.c.type(item) == "text"
        )
        before = app.game.round
        app.game.end_turn()
        assert app.game.round == before
    finally:
        root.destroy()


def test_save_continue(tmp_path):
    g = Game()
    assert g.move((1, 1), (1, 2))
    path = tmp_path / "campaign.sqlite3"
    g.save(path)
    restored = Game.load(path)
    for _ in range(5):
        assert vars(g) == vars(restored)
        g.end_turn()
        restored.end_turn()


def test_maps():
    for seed in range(26):
        for water in [0, 0.15, 0.35]:
            g = Game(seed, water)
            assert g.connected()
            for p, t in g.board.items():
                if t.land != "sea":
                    assert all(p in g.routes(q) for q in g.routes(p))


def test_stalemate_regression():
    for seed in (11, 15):
        g = Game(seed, 0.35)
        for _ in range(60):
            g.end_turn()
        assert g.result() == "Defeat"


def test_editor_keeps_last_crossing():
    app = App.__new__(App)
    app.game = Game(1, 0)
    app.draw = lambda message: None
    for y in range(11):
        app.game.board[5, y].land = "hill"
        app.change((5, y))
    assert app.game.connected()
    assert app.game.board[5, 10].land == "field"


def test_mountain_and_blockers():
    g = Game(0, 0)
    start, mid, end = (1, 1), (2, 1), (3, 1)
    for land in ("hill", "port", "town", "sea"):
        g.board[mid] = Tile(land)
        assert end not in g.targets(start, 0)
    g.board[mid] = Tile("field", 1, 2)
    assert end not in g.targets(start, 0)
    g.board[mid] = Tile("hill")
    assert g.move(start, mid)
    g.begin(0)
    assert (4, 1) in g.targets(mid, 0)
    g.board[4, 1] = Tile("hill")
    assert (4, 1) not in g.targets(mid, 0)
    g.board[end] = Tile("hill", 1, 21)
    assert g.move(mid, end)
    assert g.board[end].owner == 1


def test_ports_and_merge():
    g = Game(0, 0)
    a, b, c = (1, 1), (2, 1), (3, 1)
    g.board[b] = Tile("sea")
    assert b not in g.targets(a, 0)
    g.board[a].land = "port"
    assert c not in g.targets(a, 0)
    assert g.move(a, b)
    g.begin(0)
    assert g.move(b, c)
    assert g.board[b].owner == -1
    g.begin(0)
    g.board[b] = Tile("field", 0, 90)
    assert g.move(c, b)
    assert g.board[c].troops == 7
    assert g.board[b].troops == 99
    assert not g.targets(b, 0)
    assert b not in g.targets(c, 0)


def test_scaled_window(tmp_path):
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "window.sqlite3")
        app.resize(SimpleNamespace(width=1600, height=900))
        for pos in [(1, 1), (3, 1)]:
            x, y = center(pos)
            app.click(
                SimpleNamespace(x=x * app.scale + app.dx, y=y * app.scale + app.dy)
            )
        assert app.game.board[3, 1].troops == 16
        app.play((3, 1))
        assert app.selected is None
        app.save()
        app.load()
        assert not app.game.targets((3, 1), 0)
    finally:
        root.destroy()


def test_forecast(tmp_path):
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "forecast.sqlite3")
        g = app.game
        assert g.available() == 1
        app.motion(SimpleNamespace(x=118, y=92))
        assert app.c.find_withtag("hint")
        app.play((1, 1))
        q = (2, 1)
        app.motion(SimpleNamespace(x=170, y=92))
        assert "March 16" in app.description(q, g.board[q])
        g.board[q] = Tile("field", 0, 10)
        assert "26 troops" in app.description(q, g.board[q])
        g.board[q] = Tile("hill", 1, 20)
        assert "Defender holds" in app.description(q, g.board[q])
        g.board[q].troops = 19
        assert "Capture" in app.description(q, g.board[q])
        app.play(q)
        assert g.board[q].owner == 0
        assert g.available() == 0
        app.end()
        while app.replay:
            app.root.after_cancel(app.timer)
            app.step()
        assert g.round == 2
        assert g.available() == 2
    finally:
        root.destroy()


def test_replay_skip_matches_simulation():
    g = Game()
    other = Game()
    for _ in range(5):
        g.end_turn()
        moves = list(other.rivals())
        assert moves
        assert vars(g) == vars(other)


def test_council_and_photographs(tmp_path):
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "pact.sqlite3")
        app.button(890, 300)
        assert app.edition
        app.click(SimpleNamespace(x=400, y=311))
        app.council()
        d = next(c for c in root.winfo_children() if isinstance(c, tk.Toplevel))
        app.decide(d, 0)
        app.dismiss()
        g = app.game
        assert not g.speech()
        assert g.board[1, 1].morale == 16
        app.council()
        d = next(c for c in root.winfo_children() if isinstance(c, tk.Toplevel))
        app.decide(d, 1)
        app.dismiss()
        assert g.protected(0, 1)
        g.board[2, 1] = Tile("field", 1, 5)
        assert (2, 1) not in g.targets((1, 1), 0)
        app.save()
        app.load()
        assert vars(app.game) == vars(g)
        assert not app.game.pact(2)
        for _ in range(4):
            app.game.end_turn()
        assert not app.game.protected(0, 1)
        app.council()
        for index in range(6):
            assert app.prints.plate(index, 1).width() == 172
    finally:
        root.destroy()


def test_naval_route_for_computer():
    g = Game(4, 0)
    g.board[3, 1] = Tile("port", 2, 14)
    g.board[2, 1] = Tile("sea")
    assert g.approach(2)[3, 1] == 2
    assert (2, 1) in g.targets((3, 1), 2)
    assert (1, 1) not in g.targets((3, 1), 2)
    assert g.move((3, 1), (2, 1), 2)
    assert not g.targets((2, 1), 2)
    g.begin(2)
    assert (1, 1) in g.targets((2, 1), 2)


def test_threat_and_treaty():
    g = Game()
    assert not g.threatens_home()
    g.board[3, 1] = Tile("field", 1, 40, 15, True)
    assert g.threatens_home()
    g.board[1, 1].troops = 0
    assert g.threatens_home()
    g.board[2, 1].land = "hill"
    assert not g.threatens_home()
    g.board[2, 1] = Tile("hill", 1, 20)
    assert g.threatens_home()
    assert g.pact(1)
    assert not g.threatens_home()


def test_old_campaign_migration(tmp_path):
    import sqlite3
    from contextlib import closing

    path = tmp_path / "old.sqlite3"
    g = Game()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE campaign(seed, water, turn, actions)")
        db.execute("INSERT INTO campaign VALUES(1784,0.15,2,3)")
        db.execute("CREATE TABLE tiles(x,y,land,owner,troops)")
        db.executemany(
            "INSERT INTO tiles VALUES(?,?,?,?,?)",
            [(*p, t.land, t.owner, t.troops) for p, t in g.board.items()],
        )
    restored = Game.load(path)
    assert restored.actions == 3
    assert restored.round == 2
    assert restored.move((1, 1), (3, 1))
    restored.save(path)
    assert vars(restored) == vars(Game.load(path))


def test_downhill_march():
    g = Game(0, 0)
    g.board[2, 1] = Tile("hill", 0, 16, 5)
    assert g.move((2, 1), (4, 1))
    assert g.board[3, 1].troops == 0
    assert g.board[4, 1].troops == 16
    assert not g.targets((4, 1), 0)


@pytest.mark.parametrize("strength,left", [(90, 0), (99, 0), (110, 11)])
def test_merge_rules(strength, left):
    g = Game(0, 0)
    a, b = (2, 1), (3, 1)
    g.board[a] = Tile("field", 0, strength - 80, 6)
    g.board[b] = Tile("field", 0, 80, 10)
    expected = round((80 * 10 + (strength - 80) * 6) / strength)
    assert g.move(a, b)
    assert g.board[b].troops == strength - left
    assert g.board[b].morale == expected
    assert g.board[b].moved
    assert g.board[a].troops == left
    assert g.board[a].morale == min(expected, left)
    assert g.actions == 4
    if left:
        assert not g.move(a, b)
        assert g.move(a, (2, 2))
        assert g.board[2, 2].troops == left


def test_merge_floor():
    g = Game(0, 0)
    g.board[2, 1] = Tile("wood", 0, 20, 0)
    g.board[3, 1] = Tile("hill", 0, 80, 0)
    assert g.move((2, 1), (3, 1))
    assert g.board[3, 1].morale == 2
    assert g.board[2, 1].morale == 1


def test_terrain_remains_distinct():
    from src.atlas import ground

    for owner in range(4):
        colors = {
            ground((5, 5), Tile(land, owner)) for land in ("field", "wood", "hill")
        }
        assert len(colors) == 3
        assert ground((5, 5), Tile("sea", owner)) == ground((5, 5), Tile("sea"))


def test_march_attack_one_order():
    g = Game(0, 0)
    a, mid, b = (1, 1), (2, 1), (3, 1)
    g.board[b] = Tile("field", 1, 9, 3)
    assert b in g.targets(a, 0)
    assert g.move(a, b)
    assert g.actions == 4
    assert g.board[b].owner == 0 and g.board[b].troops == 9
    assert not g.targets(b, 0)
    assert not g.board[mid].troops and not g.board[a].troops


def test_second_hex_restrictions():
    g = Game(0, 0)
    a, mid, b = (1, 1), (2, 1), (3, 1)
    g.board[b] = Tile("field", 0, 5)
    assert b not in g.targets(a, 0)
    g.board[b].owner = 1
    for block in (Tile("field", 0, 2), Tile("hill"), Tile("field", 2, 3)):
        g.board[mid] = block
        assert not g.move(a, b)
    g.board[mid] = Tile("wood")
    assert b in g.targets(a, 0)
    g.pact(1)
    assert not g.move(a, b)
    assert g.actions == 5


def test_liberation_after_save(tmp_path):
    g = Game(0, 0)
    g.board[6, 1] = Tile("field", 2, 10)
    g.attack(FORTS[2], 1, 100)
    assert not g.alive(2)
    assert g.board[6, 1] == Tile("field", 1)
    g.attack(FORTS[3], 0, 100)
    g.save(tmp_path / "province.sqlite3")
    g = Game.load(tmp_path / "province.sqlite3")
    g.board[11, 9] = Tile("field", 0, 99, 99)
    assert g.move((11, 9), FORTS[1])
    assert not g.result()
    assert g.freed == (2,)
    assert g.board[FORTS[2]] == Tile("fort", 2, 99, 99)
    assert g.board[6, 1] == Tile("field", 0)
    assert not g.alive(3)
    assert g.overlords == {3: 0, 1: 0}
    assert g.priority(FORTS[1], FORTS[2], 0, 0) > 0


def test_multiple_provinces_return():
    g = Game()
    for j in (2, 3):
        g.attack(FORTS[j], 1, 150)
    g.attack(FORTS[1], 0, 150)
    assert g.freed == (2, 3)
    assert g.alive(2) and g.alive(3)
    assert g.overlords == {1: 0}
