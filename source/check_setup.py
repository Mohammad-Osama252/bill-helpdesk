"""Stage 1 check: data in place, settings loaded, model reachable.

Run from the repo root:  python source/check_setup.py
"""
import csv
import sys

from core.config import SOURCE_DIR, ConfigError, load_settings
from core.llm import IMAGE_TYPES, ModelError, ask

DATA_DIR = SOURCE_DIR.parent / "data"


def bill_images(folder):
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES)


def row_count(path):
    if not path.is_file():
        return None
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def report(ok, label, detail):
    print(f"[{'OK' if ok else 'FAIL'}] {label}: {detail}")
    return ok


def main() -> int:
    train = bill_images(DATA_DIR / "train" / "bills")
    test = bill_images(DATA_DIR / "test" / "bills")
    results = [
        report(len(train) == 5, "training bills", f"{len(train)} of 5"),
        report(len(test) == 10, "test bills", f"{len(test)} of 10"),
    ]
    for name, expected in (("level1.csv", 10), ("level2.csv", 120)):
        rows = row_count(DATA_DIR / "test" / "csv" / name)
        detail = "not found" if rows is None else f"{rows} of {expected} rows"
        results.append(report(rows == expected, name, detail))

    try:
        settings = load_settings()
    except ConfigError as exc:
        report(False, "settings", str(exc))
        return 1
    report(True, "settings", f"model {settings.model_name}")

    try:
        reply = ask(settings, "Reply with the single word: ready")
        results.append(report(True, "text call", reply[:80]))
        if train:
            reply = ask(
                settings,
                "Which company issued this electricity bill: KE, LESCO or IESCO? "
                "Reply with that one word only.",
                train[0],
            )
            results.append(report(True, "image call", f"{train[0].name} -> {reply[:80]}"))
    except ModelError as exc:
        results.append(report(False, "model call", str(exc)))

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
