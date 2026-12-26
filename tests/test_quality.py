import ast

from scripts.check_crap import CRAP_LIMIT, check_function, function_lines, main


def test_complexity_boundary():
    assert CRAP_LIMIT == 6
    node = ast.parse("def choose(a, b):\n    if a or b:\n        return 1\n    return 0").body[0]
    lines = function_lines(node)
    assert check_function("sample.py", node, lines, set())
    assert not check_function("sample.py", node, lines, lines)


def test_checker_exit_status(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "src"
    source.mkdir()
    module = source / "example.py"
    module.write_text("def constant(): return 1")
    monkeypatch.setattr("scripts.check_crap.Coverage.get_option", lambda *_: [str(source)])
    assert main() == 0
    module.write_text("def choose(a, b): return a or b or 0")
    assert main() == 1
