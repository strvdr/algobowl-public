#!/usr/bin/env python3
"""
Enclose Horse Daily Puzzle Scraper
===================================
Fetches the daily puzzle from enclose.horse and exports it as a CSV grid.

Usage:
    python enclose_horse_scraper.py                     # Today's puzzle
    python enclose_horse_scraper.py 2026-03-12          # Specific date
    python enclose_horse_scraper.py 2026-03-01 2026-03-12  # Date range

Output CSV format (matches HorseEnclose75.csv style):
    W = Water / Wall (impassable)
    G = Grass (open tile)
    H = Horse
    C = Cherry (+3 bonus)
    GA = Golden Apple / Gem (+10 bonus)
    B = Bee Swarm / Skull (-5 penalty)
    P1, P2, ... = Portal pairs (teleportation links)

API: https://enclose.horse/api/daily/{YYYY-MM-DD}
"""

import csv
import json
import sys
import requests
from datetime import date, datetime, timedelta
from pathlib import Path

API_URL = "https://enclose.horse/api/daily/{date}"


def fetchPuzzle(puzzleDate: str) -> dict:
    """Fetch puzzle data from the enclose.horse API."""
    url = API_URL.format(date=puzzleDate)
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.json()


def convertMapToCSVGrid(map_str: str) -> list[list[str]]:
    """
    Convert the API map string to CSV grid format.

    API symbols → CSV codes:
        .  → G   (grass)
        ~  → W   (water)
        H  → H   (horse)
        C  → C   (cherry)
        G  → GA  (golden apple / gem)
        S  → B   (bee swarm / skull)
        W or #  → W   (wall - pre-placed)
        0-9, a-z → portal pairs (P1, P2, P3, ...)
    """
    lines = [line for line in map_str.splitlines() if line.strip()]

    # First pass: collect portal characters and assign pair labels
    portalChars = {}  # char -> list of (row, col) positions
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if ch in "0123456789abcdefghijklmnopqrstuvwxyz":
                portalChars.setdefault(ch, []).append((r, c))

    # Assign portal pair labels: P1, P2, P3, ... for each unique portal character
    puzzleLabelMap = {}  # (row, col) -> label like "P1"
    pairIndex = 1
    for ch in sorted(portalChars.keys()):
        positions = portalChars[ch]
        for pos in positions:
            puzzleLabelMap[pos] = f"P{pairIndex}"
        pairIndex += 1

    # Second pass: build the grid
    grid = []
    for r, line in enumerate(lines):
        row = []
        for c, ch in enumerate(line):
            if (r, c) in puzzleLabelMap:
                row.append(puzzleLabelMap[(r, c)])
            elif ch == ".":
                row.append("G")
            elif ch == "~":
                row.append("W")
            elif ch == "H":
                row.append("H")
            elif ch == "C":
                row.append("C")
            elif ch == "G":
                row.append("GA")
            elif ch == "S":
                row.append("B")
            elif ch in ("W", "#"):
                row.append("W")
            else:
                # Unknown character — treat as grass with a warning
                print(f"  Warning: unknown tile '{ch}' at row {r}, col {c} — treating as grass")
                row.append("G")
        grid.append(row)

    return grid


def saveCSV(grid: list[list[str]], filepath: Path):
    """Write the grid to a CSV file."""
    with open(filepath, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(grid)


def processDate(puzzleDate: str, outputDir: Path) -> Path | None:
    """Fetch a single puzzle and save it. Returns the output path or None on failure."""
    print(f"Fetching puzzle for {puzzleDate}...")
    try:
        data = fetchPuzzle(puzzleDate)
    except requests.HTTPError as e:
        print(f"  ERROR: HTTP {e.response.status_code} — no puzzle found for {puzzleDate}")
        return None
    except requests.RequestException as e:
        print(f"  ERROR: {e}")
        return None

    map_str = data.get("map", "")
    if not map_str:
        print(f"  ERROR: No map data in API response for {puzzleDate}")
        return None

    # Print puzzle metadata if available
    name = data.get("name", "")
    author = data.get("author", "")
    budget = data.get("budget", "?")
    levelID = data.get("id", data.get("levelId", ""))
    optimal = data.get("optimalScore", "")
    if name:
        print(f"  Puzzle: {name}" + (f" by {author}" if author else ""))
    print(f"  Budget: {budget} walls")

    grid = convertMapToCSVGrid(map_str)
    rows, cols = len(grid), len(grid[0]) if grid else 0
    print(f"  Grid: {rows}x{cols}")

    filename = f"HorseEnclose_{puzzleDate}.csv"
    filepath = outputDir / filename
    saveCSV(grid, filepath)
    print(f"  Saved: {filepath}")

    # Save metadata (budget, etc.) to a companion JSON for the runner script
    meta = {
        "date": puzzleDate,
        "name": name,
        "author": author,
        "budget": budget,
        "optimal_score": optimal,
        "levelID": levelID,
        "rows": rows,
        "cols": cols,
    }
    metadataPath = outputDir / f"HorseEnclose_{puzzleDate}.json"
    with open(metadataPath, "w") as f:
        json.dump(meta, f, indent=2)

    return filepath


def parseDate(s: str) -> date:
    """Parse a YYYY-MM-DD string to a date object."""
    return datetime.strptime(s, "%Y-%m-%d").date()


def main():
    # Check for --output-dir flag
    args = sys.argv[1:]
    outputDir = Path("puzzles")
    if "--output-dir" in args:
        idx = args.index("--output-dir")
        outputDir = Path(args[idx + 1])
        args = args[:idx] + args[idx + 2:]

    outputDir.mkdir(parents=True, exist_ok=True)

    if len(args) == 0:
        # Today's puzzle
        today = date.today().isoformat()
        processDate(today, outputDir)

    elif len(args) == 1:
        # Single date
        processDate(args[0], outputDir)

    elif len(args) == 2:
        # Date range
        start = parseDate(args[0])
        end = parseDate(args[1])
        if start > end:
            start, end = end, start

        current = start
        count = 0
        while current <= end:
            result = processDate(current.isoformat(), outputDir)
            if result:
                count += 1
            current += timedelta(days=1)
            print()

        print(f"Done — saved {count} puzzle(s).")

    else:
        print("Usage:")
        print("  python encloseHorseScraper.py                          # Today's puzzle")
        print("  python encloseHorseScraper.py 2026-03-12               # Specific date")
        print("  python encloseHorseScraper.py 2025-12-30 2026-03-15    # Date range")
        print("  python encloseHorseScraper.py 2026-03-12 --output-dir ./my_puzzles")
        print()
        print("Output goes to ./puzzles/ by default (CSV + JSON metadata per puzzle).")


if __name__ == "__main__":
    main()
