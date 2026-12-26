import tkinter as tk
from types import SimpleNamespace

import pytest

from src.app import App, center
from src.game import FORTS, Game, Tile


def test_campaign():
    g = Game()
    assert not g.move((1, 1), (3, 1))
    assert g.move((1, 1), (2, 1))
    assert g.board[2, 1].troops == 13
    g.board[3, 1] = Tile("hill", 1, 12)
    assert g.move((2, 1), (3, 1))
    assert g.board[3, 1].owner == 1
    assert g.board[3, 1].troops == 1
    g.actions = 0
    assert not g.move((1, 2), (1, 1))
    for p in FORTS[1:]:
        g.attack(p, 0, 20)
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
        app.button(900, 509)
        app.play((0, 0))
        app.button(900, 509)
        for p in [(1, 1), (2, 1)]:
            x, y = center(p)
            app.click(SimpleNamespace(x=x, y=y))
        assert app.game.actions == 4
        app.button(900, 313)
        saved = app.game.board.copy()
        app.button(900, 460)
        assert app.game.water == 0.35
        app.button(900, 362)
        assert app.game.board == saved
        app.click(SimpleNamespace(x=900, y=264))
        assert app.game.round == 2
        root.update()
    finally:
        root.destroy()


@pytest.mark.parametrize("water,outcome", [(0.15, "Victory"), (0.35, "Defeat")])
def test_play_through_window(tmp_path, water, outcome):
    root = tk.Tk()
    root.withdraw()
    try:
        app = App(root, tmp_path / "replay.sqlite3")
        app.game = Game(1784, water)
        app.draw("Ready")
        for _ in range(10):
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
                assert g.actions == before - 1
            if g.result():
                break
            app.button(900, 264)
        assert app.game.result() == outcome
        assert any(
            app.c.itemcget(item, "text") == outcome
            for item in app.c.find_all()
            if app.c.type(item) == "text"
        )
        before = app.game.round
        app.button(900, 264)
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
