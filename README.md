# Enclose Horse Scraper & Batch Runner

Tools for fetching daily [enclose.horse](https://enclose.horse) puzzles and batch-running a solver against them.

Fetches puzzle data from the `enclose.horse/api/daily/{date}` endpoint and exports each puzzle in the [AlgoBOWL assignment input format](https://enclose.horse) with a companion JSON metadata file (containing the wall budget, optimal score, etc.).

## Setup

```bash
pip install requests
```

## encloseHorseScraper.py

### Usage

```bash
python encloseHorseScraper.py                              # Today's puzzle
python encloseHorseScraper.py 2026-03-12                   # Specific date
python encloseHorseScraper.py 2025-12-30 2026-03-16        # Date range
python encloseHorseScraper.py --output-dir ./my_puzzles 2026-03-12
```

Output goes to `./puzzles/` by default:

```
puzzles/
├── puzzle_2025-12-30.txt
├── puzzle_2025-12-30.json
├── puzzle_2025-12-31.txt
├── puzzle_2025-12-31.json
└── ...
```

### Input Format (`.txt`)

Each `.txt` file follows the AlgoBOWL assignment spec:

```
5                 ← wall budget
9 13              ← rows, columns
##########..#     ← R lines of grid characters
#...#...#...#
.WHW..a.#.p.#
...
1                 ← number of portal pairs
2 10 6 2          ← r1 c1 r2 c2 (0-indexed)
```

### Tile Mapping

| API Symbol | Output Character | Meaning |
|---|---|---|
| `.` | `.` | Grass |
| `~` | `#` | Water |
| `H` | `H` | Horse |
| `W` | `W` | Wall (pre-placed) |
| `C` | `c` | Cherry (+3) |
| `G` | `a` | Golden Apple (+10) |
| `S` | `b` | Bee Swarm (−5) |
| `0`–`9`, `a`–`z` (portal chars) | `p` | Portal (pairs listed separately) |

### Metadata JSON

Each `.json` file contains:

```json
{
  "date": "2026-03-12",
  "name": "Puzzle Name",
  "author": "Shivers",
  "budget": 10,
  "optimal_score": 42,
  "rows": 15,
  "cols": 15
}
```

## encloseHorseBatchRunner.py

Runs a compiled solver binary on every scraped puzzle, reading metadata from the companion JSON files. Solver output is saved to individual result files and a summary table is printed at the end.

### Usage

```bash
python encloseHorseBatchRunner.py                                  # Defaults
python encloseHorseBatchRunner.py --puzzle-dir ./puzzles            # Custom puzzle directory
python encloseHorseBatchRunner.py --solver ./main                   # Custom solver binary
python encloseHorseBatchRunner.py --timeout 600                     # 10 min per puzzle
```

The solver binary should accept a single argument (the `.txt` puzzle file path):

```bash
<solver> puzzle_2025-12-30.txt
```

Results are saved to `puzzles/results/`:

```
puzzles/results/
├── puzzle_2025-12-30_result.txt
├── puzzle_2025-12-31_result.txt
├── ...
└── summary.txt
```

### Summary Output

```
Date           Budget   Score Optimal   Gap Status
----------------------------------------------------------------------
2025-12-30         10      38      68    30 VALID
2025-12-31         14      24      90    66 VALID
...
----------------------------------------------------------------------
Puzzles: 82  |  Solved: 80  |  Optimal: 3  |  Avg gap: 34.2
```
