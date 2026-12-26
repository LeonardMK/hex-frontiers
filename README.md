# Hex Frontiers

A local, single-player campaign for macOS. Command Albion on a fictional
nineteenth-century map. Capture all three rival home forts while protecting
Alden in the northwest. Losing Alden ends the campaign immediately.

## Play

Open **Hex Frontiers.app**. The app includes its own Python runtime and all
photographs. No server, account or network is required. Press **F** to toggle
fullscreen and **Escape** to leave it.

1. Select the red army in Alden. Click any outlined destination once. You can
   also click the selected army again or right-click to clear the selection.
2. Hover over a destination to preview a move, merge or battle. A red pointer
   marks a ready army. A grey counter with a check mark has already moved.
3. Choose **End turn** or press **Space**. Use the same control again to skip
   the remaining rival moves. Watch the red warning around Alden. It indicates
   potential reach, not a prediction of which attack the AI will choose.
4. Click the newspaper for a larger photograph. A special edition appears for
   fallen forts, council decisions and the end of the game. Click or press
   Space to return. Photos and historical credits are in [the archive](src/assets/CREDITS.md).
   The correspondence, borders and chronology are fictional.

## Field manual

- Each army moves once, up to five orders a turn. The counter shows how many
  orders you can currently use. Starting with one army gives one order.
- Move the entire army up to two hexes on land. Woods are passable. Mountains
  end a march and grant one defence point. You can march two hexes downhill
  through open ground or woods, but only one from mountain to mountain.
  Occupied hexes and settlements block passage. Troops never split on the march.
- A port allows embarkation. Spend at least one turn afloat before landing.
  You can sail two hexes or sail one and land. Landing ends the order.
- Click an enemy up to two hexes away to march and attack in one order.
  The intermediate tile must be passable and empty. Merge only with adjacent allies. Strength is white, morale is coral.
  Add the two to get combat power. Defenders win ties. A victorious army retains
  the difference in power, with a minimum of one and a maximum of 99.
  Merging rounds the troop-weighted morale average and applies the faction
  floor, capped at the resulting troop count. Excess troops over 99 stay at the
  source and may still move. The merged army is spent. A full army cannot accept another army.
- Empty rural neighbours are annexed with a peaceful land move. Enter a town,
  port or fort directly to capture it. Taking a rival home fort disbands the
  defeated armies and transfers their territory. Each province of the defeated
  empire regains only its original capital with 99 troops and 99 morale.
  Defeat the restored kingdoms as well to win.
- At turn end, forts recruit ten soldiers and towns five. Each rural tile adds
  one soldier and each port five to a pool shared by production sites. Idle
  armies lose morale subject to the faction floor. Captures raise morale.
- The **War council** offers one speech to maximise morale and one four-turn
  non-aggression pact per campaign. Both are free. The pact blocks attacks and
  annexation of the other party's land. Council decisions are saved.
- **New campaign** rerolls the map at the current water level. **New map**
  shows the next water level. Before the first order, **Terrain** lets you
  cycle neutral land through field, wood, mountain and sea. The last land
  route to a settlement cannot be flooded. Ports adapt to the coast.
- **Save** replaces the single SQLite slot. **Load** restores it, replacing
  unsaved progress. There is no automatic save. The file lives at
  `~/Library/Application Support/Hex Frontiers/campaign.sqlite3`.
  Earlier saves retain existing troop placements. Their new morale and move
  flags start at zero because the old database never stored these values.

## Run from source

Use Python 3.13 with Tk and uv.

```sh
uv sync --locked
uv run pre-commit install
uv run python -m src.app
uv run pre-commit run --all-files
```

Window tests need a graphical desktop. The local hook checks Ruff, pytest,
coverage and a maximum CRAP score of six per function. Install it on every clone.

## Build on macOS

```sh
uv run pyinstaller --windowed --name "Hex Frontiers" --add-data "src/assets:src/assets" src/app.py
open "dist/Hex Frontiers.app"
```

The local build is not notarized for distribution.
