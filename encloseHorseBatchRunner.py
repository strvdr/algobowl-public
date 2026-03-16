#!/usr/bin/env python3
"""
Enclose Horse Batch Runner
============================
Runs encloseHorse.py on all scraped puzzle CSVs, reading the wall budget
from each puzzle's companion .json metadata file.

Usage:
    python run_all_puzzles.py                          # Default: puzzles/ dir, solver in current dir
    python run_all_puzzles.py --puzzle-dir ./puzzles    # Custom puzzle directory
    python run_all_puzzles.py --solver ./encloseHorse5.py  # Custom solver path

Expected file layout (from enclose_horse_scraper.py):
    puzzles/
        HorseEnclose_2025-12-30.csv
        HorseEnclose_2025-12-30.json   ← contains {"budget": 10, ...}
        HorseEnclose_2025-12-31.csv
        HorseEnclose_2025-12-31.json
        ...

For each puzzle, the script runs:
    python3 <solver> <budget> < <csv_file>

and saves stdout + stderr to:
    puzzles/results/HorseEnclose_2025-12-30_result.txt
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def findPuzzles(puzzle_dir: Path) -> list[tuple[Path, Path]]:
    """Find all (csv, json) pairs sorted by date."""
    csvs = sorted(puzzle_dir.glob("HorseEnclose_*.csv"))
    pairs = []
    for csvPath in csvs:
        jsonPath = csvPath.with_suffix(".json")
        if jsonPath.exists():
            pairs.append((csvPath, jsonPath))
        else:
            print(f"WARNING: No metadata file for {csvPath.name}, skipping. "
                  f"(Expected: {jsonPath.name})")
    return pairs


def runSolver(solverPath: Path, csvPath: Path, budget: int, outputPath: Path, timeout: int) -> bool:
    """Run the solver on a single puzzle. Returns True on success."""
    cmd = [sys.executable, str(solverPath), str(budget)]

    try:
        with open(csvPath, "r") as csv_in:
            result = subprocess.run(
                cmd,
                stdin=csv_in,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

        # Write combined output to result file
        with open(outputPath, "w") as f:
            if result.stdout:
                f.write(result.stdout)
            if result.stderr:
                f.write("\n--- STDERR ---\n")
                f.write(result.stderr)

        if result.returncode != 0:
            print(f"  EXIT CODE {result.returncode}")
            return False

        return True

    except subprocess.TimeoutExpired:
        with open(outputPath, "w") as f:
            f.write(f"TIMEOUT: solver exceeded {timeout}s limit\n")
        print(f"  TIMEOUT after {timeout}s")
        return False
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def extractScore(outputPath: Path) -> str:
    """Try to extract the 'Best enclosure: N tiles' line from solver output."""
    try:
        text = outputPath.read_text()
        for line in text.splitlines():
            if "Best enclosure:" in line:
                return line.strip()
            if "No enclosure possible" in line:
                return "No enclosure found"
        return "Score not found in output"
    except Exception:
        return "Could not read output"


def main():
    parser = argparse.ArgumentParser(description="Batch-run encloseHorse solver on scraped puzzles")
    parser.add_argument("--puzzle-dir", type=Path, default=Path("puzzles"),
                        help="Directory containing CSV + JSON puzzle files (default: ./puzzles)")
    parser.add_argument("--solver", type=Path, default=Path("encloseHorse5.py"),
                        help="Path to the solver script (default: ./encloseHorse5.py)")
    parser.add_argument("--timeout", type=int, default=300,
                        help="Timeout per puzzle in seconds (default: 300)")
    args = parser.parse_args()

    if not args.solver.exists():
        print(f"ERROR: Solver not found at {args.solver}")
        sys.exit(1)

    if not args.puzzle_dir.exists():
        print(f"ERROR: Puzzle directory not found at {args.puzzle_dir}")
        print(f"  Run the scraper first:")
        print(f"    python enclose_horse_scraper.py 2025-12-30 {__import__('datetime').date.today()}")
        sys.exit(1)

    pairs = findPuzzles(args.puzzle_dir)
    if not pairs:
        print(f"No puzzle CSV+JSON pairs found in {args.puzzle_dir}")
        sys.exit(1)

    resultsDir = args.puzzle_dir / "results"
    resultsDir.mkdir(exist_ok=True)

    print(f"Found {len(pairs)} puzzle(s) in {args.puzzle_dir}")
    print(f"Solver: {args.solver}")
    print(f"Timeout: {args.timeout}s per puzzle")
    print(f"Results: {resultsDir}/")
    print("=" * 60)

    summary = []

    for i, (csvPath, jsonPath) in enumerate(pairs, 1):
        meta = json.loads(jsonPath.read_text())
        puzzleDate = meta.get("date", csvPath.stem)
        budget = meta.get("budget")
        name = meta.get("name", "")
        optimal = meta.get("optimalScore", "")

        if budget is None or budget == "?":
            print(f"\n[{i}/{len(pairs)}] {puzzleDate}: SKIPPED (no budget in metadata)")
            summary.append((puzzleDate, name, "N/A", "SKIPPED", optimal))
            continue

        outputPath = resultsDir / f"HorseEnclose_{puzzleDate}_result.txt"

        header = f"\n[{i}/{len(pairs)}] {puzzleDate}"
        if name:
            header += f" — {name}"
        header += f" (budget={budget})"
        if optimal:
            header += f" [optimal={optimal}]"
        print(header)

        success = runSolver(args.solver, csvPath, budget, outputPath, args.timeout)
        scoreLine = extractScore(outputPath) if success else "FAILED"
        print(f"  → {scoreLine}")
        print(f"  Output: {outputPath}")

        summary.append((puzzleDate, name, budget, scoreLine, optimal))

    # Print summary table
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"{'Date':<12} {'Budget':>6} {'Result':<30} {'Optimal':>7}")
    print("-" * 60)
    for puzzleDate, name, budget, scoreLine, optimal in summary:
        print(f"{puzzleDate:<12} {str(budget):>6} {scoreLine:<30} {str(optimal):>7}")

    # Save summary to file
    summaryPath = resultsDir / "summary.txt"
    with open(summaryPath, "w") as f:
        f.write(f"{'Date':<12} {'Budget':>6} {'Result':<30} {'Optimal':>7}\n")
        f.write("-" * 60 + "\n")
        for puzzleDate, name, budget, scoreLine, optimal in summary:
            f.write(f"{puzzleDate:<12} {str(budget):>6} {scoreLine:<30} {str(optimal):>7}\n")
    print(f"\nSummary saved to {summaryPath}")


if __name__ == "__main__":
    main()
