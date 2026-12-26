# Hex Frontiers

An offline, single-player strategy game for Python 3.13 with Tk and SQLite.

## Run

With Python 3.13 and Tk installed, run `python3.13 -m src.app` from the project root.
For development, install uv and run

```sh
uv sync --locked
uv run pre-commit install
uv run pre-commit run --all-files
uv run python -m src.app
```

Window tests require a graphical session. The local hooks check Ruff, pytest with
coverage and a maximum CRAP score of 6 per function. Install them on each clone.

## Play

You lead red Albion against three computer rivals. Click an army with at least
two troops, then a highlighted neighbour. Each of five orders moves all but
one troop one hex. You can move the same army again. Friendly forces merge.
Attacks subtract defenders from attackers. Occupied hills add one defence.
Ties leave one defender. Woods are decorative and water blocks movement.

End turn runs the rivals. At the start of each side's turn, garrisons below
12 receive five troops in forts and three in towns. Capture a rival's original
fort to neutralize its remaining territory. Lose your own and the campaign ends.
Eliminate all rivals to win.

New map rerolls terrain. Water target cycles the sea probability for random
tiles and starts a fresh map. Roads through the map are kept open at generation.
Before the first order, Edit terrain cycles empty tiles through field, wood,
hill and sea. The editor skips water where it would disconnect a fort or town.

Save overwrites one local slot. Load replaces current progress. There is no
autosave. On macOS the file is
`~/Library/Application Support/Hex Frontiers/campaign.sqlite3`.

## Build on macOS

```sh
uv run pyinstaller --windowed --name "Hex Frontiers" src/app.py
open "dist/Hex Frontiers.app"
```

The local build includes Python and runs offline. It is not notarized for distribution.
