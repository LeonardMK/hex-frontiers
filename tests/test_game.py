import tkinter as tk
from types import SimpleNamespace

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
