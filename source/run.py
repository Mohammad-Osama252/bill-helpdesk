"""Generate level1.csv and level2.csv from a folder of bill images.

Run from the repo root:
    python source/run.py data/test/bills
    python source/run.py <folder> --out <folder>   write somewhere other than output/
    python source/run.py <folder> --fresh          ignore cached model replies
    python source/run.py <folder> --plain          built-in answer wording (bills are
                                                   still read by the model)
"""
import argparse
import sys
from pathlib import Path

from core.config import ConfigError, load_settings
from core.results import OUTPUT_DIR, ResultsError, generate


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate both CSVs from a folder of bills.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--fresh", action="store_true", help="ignore cached model replies")
    parser.add_argument("--plain", action="store_true", help="use the built-in answer wording")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Urdu text on a Windows console
    try:
        results = generate(load_settings(), args.folder, args.out, use_cache=not args.fresh,
                           plain=args.plain, progress=lambda text: print(text, flush=True))
    except (ConfigError, ResultsError) as exc:
        print(exc)
        return 1

    print("\nBill          Status        Model wording  Reasons")
    for result in results:
        worded = sum(a.source == "model" for a in result.answers)
        print(f"{result.bill_id:<13} {result.status:<13} {worded:>2} of {len(result.answers):<8} "
              f"{'; '.join(result.reasons)}")
    if not args.plain:
        for result in results:
            for answer in result.answers:
                if answer.source != "model":
                    print(f"Built-in wording for {result.bill_id} {answer.question_id}: "
                          f"{answer.problem}")
    total = sum(len(r.answers) for r in results)
    print(f"\nWrote {len(results)} and {total} rows to {args.out}. Both files passed validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
