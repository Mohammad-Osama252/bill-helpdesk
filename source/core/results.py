"""Build and check level1.csv and level2.csv (SPEC section 9).

Used by run.py, validate.py and, later, the app's generate button. Rows come from
the blank templates, bills are read and answered by the same code as the app, and
the files are written only when every bill worked and both files pass the checks.
"""
import csv
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from .answer import QUESTION_TEMPLATE, Answer, AnswerError, answer_bill, load_questions
from .checks import bill_checks, case_status
from .config import SOURCE_DIR, Settings
from .llm import IMAGE_TYPES
from .privacy import find_identifiers
from .reader import ReadError, read_bill
from .schema import Level1, level1_json

LEVEL1_TEMPLATE = SOURCE_DIR / "templates" / "level1.csv"
OUTPUT_DIR = SOURCE_DIR.parent / "output"
LEVEL1_HEADER = ["bill_id", "json"]
LEVEL2_HEADER = ["bill_id", "question_id", "question", "answer"]


class ResultsError(Exception):
    """The CSV files could not be produced. The message is safe to show to staff."""


@dataclass(frozen=True)
class BillResult:
    bill_id: str
    json_text: str
    answers: list[Answer]
    status: str
    reasons: list[str]


def find_bills(folder: Path) -> dict[str, Path]:
    """{bill_id: image path} for every PNG or JPG in the folder."""
    folder = Path(folder)
    if not folder.is_dir():
        raise ResultsError(f"Not a folder: {folder}")
    bills = {}
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in IMAGE_TYPES:
            continue
        if path.stem in bills:
            raise ResultsError(f"Two images are named {path.stem}. Keep one of them.")
        bills[path.stem] = path
    if not bills:
        raise ResultsError(f"No PNG or JPG bills in {folder}")
    return bills


def _read_template(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def expected_rows(bill_ids=None) -> tuple[list[str], list[tuple[str, str, str]]]:
    """(level1 bill_ids, level2 (bill_id, question_id, question)) in output order.

    Without bill_ids, or with exactly the template's bills, the template order is
    kept. Any other set gets the same 12 questions per bill, sorted by bill_id.
    """
    template_ids = [row["bill_id"] for row in _read_template(LEVEL1_TEMPLATE)]
    if bill_ids is None or set(bill_ids) == set(template_ids):
        rows = [(r["bill_id"], r["question_id"], r["question"])
                for r in _read_template(QUESTION_TEMPLATE)]
        return template_ids, rows
    ids = sorted(bill_ids)
    questions = load_questions()
    return ids, [(b, q, text) for b in ids for q, text in questions.items()]


def process_bill(settings: Settings, bill_id: str, image: Path, use_cache: bool = True,
                 plain: bool = False) -> BillResult:
    """Read, check and answer one bill. plain=True uses the built-in wording."""
    record = read_bill(settings, image, use_cache=use_cache)
    json_text = level1_json(record.level1)
    kinds = find_identifiers(json_text)
    if kinds:
        raise ResultsError(f"{bill_id}: the Level 1 JSON contains a {kinds[0]}.")
    answers = answer_bill(None if plain else settings, record, use_cache=use_cache)
    status, reasons = case_status(record.level1, bill_checks(record))
    return BillResult(bill_id, json_text, answers, status, reasons)


# ---------- checking ----------

def _rows(path: Path, header: list[str]) -> tuple[list[list[str]], list[str]]:
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [], [f"{path.name}: cannot be read as UTF-8. {exc}"]
    if text.startswith("\ufeff"):
        return [], [f"{path.name}: starts with a byte-order mark (re-saved by an editor?)."]
    rows = list(csv.reader(text.splitlines(keepends=True)))
    if not rows or rows[0] != header:
        return [], [f"{path.name}: the columns must be {','.join(header)}."]
    bad = [n for n, row in enumerate(rows[1:], 2) if len(row) != len(header)]
    if bad:
        return [], [f"{path.name}: wrong number of cells in row {bad[0]}."]
    return rows[1:], []


def _not_a_number(name):
    raise ValueError(f"{name} is not valid JSON")


def _json_problem(cell: str) -> str:
    if not cell.strip():
        return "the json cell is empty."
    if "\n" in cell or "\r" in cell:
        return "the JSON is not on one line."
    try:
        data = json.loads(cell, parse_constant=_not_a_number)
    except ValueError as exc:
        return f"invalid JSON. {exc}"
    fields = list(Level1.model_fields)
    if not isinstance(data, dict) or list(data) != fields:
        return f"the JSON must have the {len(fields)} Level 1 fields, in order."
    try:
        Level1.model_validate_json(cell, strict=True)  # "12" is not a number
    except ValidationError as exc:
        error = exc.errors()[0]
        return f"{'.'.join(map(str, error['loc']))}: {error['msg']}"
    kinds = find_identifiers(cell)
    return f"contains a {kinds[0]}." if kinds else ""


def validate_files(level1_path: Path, level2_path: Path, bill_ids=None) -> list[str]:
    """Every problem found, as readable lines. Empty means both files pass."""
    ids, questions = expected_rows(bill_ids)
    first, problems = _rows(Path(level1_path), LEVEL1_HEADER)
    second, more = _rows(Path(level2_path), LEVEL2_HEADER)
    problems += more

    if not any("level1" in p for p in problems):
        if [row[0] for row in first] != ids:
            problems.append(f"level1.csv: expected {len(ids)} rows in template order, "
                            f"found {len(first)}.")
        for bill_id, cell in first:
            problem = _json_problem(cell)
            if problem:
                problems.append(f"level1.csv {bill_id}: {problem}")

    if not any("level2" in p for p in problems):
        if [tuple(row[:3]) for row in second] != questions:
            problems.append(f"level2.csv: expected {len(questions)} rows with the template's "
                            f"bill_id, question_id and question, found {len(second)}.")
        for bill_id, question_id, _, text in second:
            if not text.strip():
                problems.append(f"level2.csv {bill_id} {question_id}: the answer is empty.")
            elif find_identifiers(text):
                problems.append(f"level2.csv {bill_id} {question_id}: contains a "
                                f"{find_identifiers(text)[0]}.")
    return problems


# ---------- generating ----------

def _write(path: Path, header: list[str], rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)  # CRLF line ends, as in the templates
        writer.writerow(header)
        writer.writerows(rows)


def write_results(results: list[BillResult], out_dir: Path) -> tuple[Path, Path]:
    """Write both CSVs. Existing files are replaced only if the new ones pass."""
    by_id = {result.bill_id: result for result in results}
    ids, questions = expected_rows(by_id)
    answers = {(r.bill_id, a.question_id): a.text for r in results for a in r.answers}
    out_dir = Path(out_dir)
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out_dir) as staging:
            staged = [Path(staging) / "level1.csv", Path(staging) / "level2.csv"]
            _write(staged[0], LEVEL1_HEADER, [(b, by_id[b].json_text) for b in ids])
            _write(staged[1], LEVEL2_HEADER,
                   [(b, q, text, answers.get((b, q), "")) for b, q, text in questions])
            problems = validate_files(*staged, bill_ids=by_id)
            if problems:
                raise ResultsError("Nothing was written. " + " ".join(problems[:5]))
            final = [out_dir / path.name for path in staged]
            for source, target in zip(staged, final):
                os.replace(source, target)
    except OSError as exc:
        raise ResultsError(f"Cannot write to {out_dir}. Close the CSV files if they are "
                           f"open in another program. {exc}") from exc
    return final[0], final[1]


def generate(settings: Settings, folder: Path, out_dir: Path = OUTPUT_DIR,
             use_cache: bool = True, plain: bool = False,
             progress=lambda message: None) -> list[BillResult]:
    """Every bill in the folder -> level1.csv and level2.csv in out_dir.

    Every bill is tried, so one run shows every failure. Nothing is written
    unless all succeed. Replies are cached, so a second run repeats only what failed.
    """
    bills = find_bills(folder)
    ids, _ = expected_rows(bills)
    results, failures = [], []
    for position, bill_id in enumerate(ids, 1):
        progress(f"[{position}/{len(ids)}] {bill_id}")
        try:
            results.append(process_bill(settings, bill_id, bills[bill_id], use_cache, plain))
        except (ReadError, AnswerError, ResultsError) as exc:
            progress(f"    failed: {exc}")
            failures.append(bill_id)
    if failures:
        raise ResultsError(f"No CSV files were written: {len(failures)} of {len(ids)} bills "
                           f"failed ({', '.join(failures)}). Fix the cause and run again.")
    write_results(results, out_dir)
    return results
