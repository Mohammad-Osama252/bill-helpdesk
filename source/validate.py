"""Check level1.csv and level2.csv against the templates.

Run from the repo root:
    python source/validate.py                      checks output/ (the 10 test bills)
    python source/validate.py --out <folder>       checks CSVs somewhere else
    python source/validate.py --bills <folder>     expect the bills in that folder
"""
import argparse
import sys
from pathlib import Path

from core.results import OUTPUT_DIR, ResultsError, expected_rows, find_bills, validate_files


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the two CSV files.")
    parser.add_argument("--out", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--bills", type=Path, help="default: the bills in the templates")
    args = parser.parse_args()
    try:
        bill_ids = list(find_bills(args.bills)) if args.bills else None
        problems = validate_files(args.out / "level1.csv", args.out / "level2.csv", bill_ids)
    except ResultsError as exc:
        print(exc)
        return 1
    if problems:
        print("\n".join(problems))
        print(f"\nFailed: {len(problems)} problem(s).")
        return 1
    ids, rows = expected_rows(bill_ids)
    print(f"Passed: level1.csv has {len(ids)} rows and level2.csv has {len(rows)} rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
