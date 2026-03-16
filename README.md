# Enclose Horse Scraper & Batch Runner

Tools for fetching daily [enclose.horse](https://enclose.horse) puzzles and batch-running a solver against them.

## Setup

```bash
pip install requests networkx
```

## Quick Start

```bash
# 1. Scrape all puzzles from Day 1 to today (don't do this if you can avoid it - I've already provided puzzles through today's date in the /puzzles directory)
python encloseHorseScraper.py 2025-12-30 2026-03-16

# 2. Run your solver on every puzzle
python encloseHorseBatchRunner.py --solver encloseHorse.py
```

## encloseHorseScraper.py

Fetches puzzle data from the `enclose.horse/api/daily/{date}` endpoint and exports each puzzle as a CSV grid with a companion JSON metadata file (containing the wall budget, optimal score, etc.).

### Usage

```bash
python encloseHorseScraper.py                              # Today's puzzle
python encloseHorseScraper.py 2026-03-12                   # Specific date
python encloseHorseScraper.py 2025-12-30 2026-03-16        # Date range
python encloseHorseScraper.py 2026-03-12 --output-dir ./my_puzzles
```

Output goes to `./puzzles/` by default:

```
puzzles/
├── HorseEnclose_2025-12-30.csv
├── HorseEnclose_2025-12-30.json
├── HorseEnclose_2025-12-31.csv
├── HorseEnclose_2025-12-31.json
└── ...
```

### CSV Tile Mapping

| API Symbol | CSV Code | Meaning |
|---|---|---|
| `.` | `G` | Grass |
| `~` | `W` | Water |
| `W` / `#` | `W` | Wall (pre-placed) |
| `H` | `H` | Horse |
| `C` | `C` | Cherry (+3) |
| `G` | `GA` | Golden Apple (+10) |
| `S` | `B` | Bee Swarm (-5) |
| `0`–`9`, `a`–`z` | `P1`, `P2`, ... | Portal pairs |

### Metadata JSON

Each `.json` file contains (optimal score not yet working, if you can figure that out that would be cool :) ):

```json
{
  "date": "2026-03-12",
  "name": "Puzzle Name",
  "author": "Shivers",
  "budget": 10,
  "optimal_score": 42,
  "levelID": "abc123",
  "rows": 15,
  "cols": 15
}
```

## encloseHorseBatchRunner.py

Runs `encloseHorse.py` (or any compatible solver) on every scraped puzzle, reading the wall budget from the JSON metadata. Solver output is saved to individual result files and a summary table is printed at the end.

### Usage

```bash
python encloseHorseBatchRunner.py                                  # Defaults
python encloseHorseBatchRunner.py --puzzle-dir ./puzzles            # Custom puzzle directory
python encloseHorseBatchRunner.py --solver ./encloseHorse.py       # Custom solver path
python encloseHorseBatchRunner.py --timeout 600                     # 10 min per puzzle
```

For each puzzle, the runner executes:

```bash
python3 <solver> <budget> < HorseEnclose_<date>.csv
```

Results are saved to `puzzles/results/`:

```
puzzles/results/
├── HorseEnclose_2025-12-30_result.txt
├── HorseEnclose_2025-12-31_result.txt
├── ...
└── summary.txt
```

### Summary Output

```
Date           Budget Result                         Optimal
------------------------------------------------------------
2025-12-30         10 Best enclosure: 38 tiles            42
2025-12-31          8 Best enclosure: 51 tiles            55
...
```
