"""What the helpdesk screen shows for a bill. No Streamlit here.

A case is one uploaded bill, read by the same reader as the CSV command and checked
by the same checks. The draft reply is built in code around an answer, so it adds
no figure of its own.
"""
import hashlib
import io
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .answer import FALLBACK
from .checks import CheckResult, bill_checks, case_status
from .config import Settings
from .facts import label
from .reader import ReadError, read_bill
from .results import OUTPUT_DIR, expected_rows, find_bills
from .schema import BillRecord
from .wording import day, money, num

NOT_AVAILABLE = "Not available"
PHOTO_LIMIT = 3.2  # the 12 clean challenge bills measure 3.8 or more, the 3 photos 2.7 or less
PHOTO_WARNING = ("This image looks like a photo or is tilted, so small figures can be misread. "
                 "Compare the details and the history with the image before replying.")
PROVIDERS = {"KE": "K-Electric"}


@dataclass(frozen=True)
class Case:
    key: str  # hash of the image, so the same file is one case
    name: str
    image: bytes
    record: BillRecord
    checks: list[CheckResult]
    status: str
    reasons: list[str]
    photo: bool = False  # advice for staff only: the status rule does not use it


def image_key(image: bytes) -> str:
    return hashlib.sha256(image).hexdigest()[:16]


def straightness(image: bytes) -> float | None:
    """How sharply the page's rows line up: about 4 for a clean scan, less for a photo.

    Rows of print and ruled lines stand out when a page is flat and straight. Turning a clean scan
    by one degree blurs them, but a tilted, creased or curved page has little to lose.
    None if the image has no rows to measure.
    """
    try:
        with Image.open(io.BytesIO(image)) as picture:
            page = picture.convert("L")
    except (OSError, ValueError):
        return None
    page.thumbnail((700, 700))
    width, height = page.size
    inner = (width // 6, height // 6, width - width // 6, height - height // 6)

    def contrast(angle):
        turned = page.rotate(angle, Image.Resampling.BILINEAR, fillcolor=255).crop(inner)
        rows = list(turned.resize((1, turned.height), Image.Resampling.BOX).tobytes())
        return sum((a - b) ** 2 for a, b in zip(rows, rows[1:]))

    turned = (contrast(-1) + contrast(1)) / 2
    return contrast(0) / turned if turned else None


def looks_like_photo(image: bytes) -> bool:
    value = straightness(image)
    return value is not None and value < PHOTO_LIMIT


def open_case(settings: Settings, name: str, image: bytes) -> Case:
    """Read and check one uploaded image. Raises ReadError with a message for staff."""
    name = Path(name).name
    try:
        with Image.open(io.BytesIO(image)) as picture:
            if picture.format not in ("PNG", "JPEG"):
                raise ReadError(f"{name}: only PNG and JPG images are supported.")
            picture.load()  # fails on a damaged or cut-off file
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise ReadError(f"{name}: this file is not a readable image. "
                        f"Upload the PNG or JPG again.") from exc
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / name
            path.write_bytes(image)
            record = read_bill(settings, path)
    except OSError as exc:
        raise ReadError(f"{name}: the file could not be processed. {exc}") from exc
    checks = bill_checks(record)
    status, reasons = case_status(record.level1, checks)
    return Case(image_key(image), name, image, record, checks, status, reasons,
                looks_like_photo(image))


# ---------- text for the screen ----------

def amount(value) -> str:
    """An amount as printed, with its sign: -1,234 stays a negative figure."""
    if value is None:
        return NOT_AVAILABLE
    return f"PKR {'-' if value < 0 else ''}{money(abs(value)).removeprefix('PKR ')}"


def plain(value) -> str:
    """A reading, load or unit figure, as printed."""
    if value is None:
        return NOT_AVAILABLE
    if isinstance(value, str):
        return value
    text = repr(float(value)) if isinstance(value, float) else str(value)
    return text.removesuffix(".0")


def date_text(value) -> str:
    return NOT_AVAILABLE if value is None else day(value)


def month_text(value) -> str:
    return NOT_AVAILABLE if value is None else label(value)


def provider_text(value) -> str:
    return NOT_AVAILABLE if value is None else PROVIDERS.get(value, value)


def case_row(case: Case) -> dict:
    bill = case.record.level1
    return {
        "Bill": Path(case.name).stem,
        "Provider": provider_text(bill.provider),
        "Bill month": month_text(bill.bill_month),
        "Payable by due date": amount(bill.payable_within_due_date),
        "Due date": date_text(bill.due_date),
        "Status": case.status,
    }


def check_row(check: CheckResult) -> dict:
    def side(name, value):
        if value is None:
            return f"{name}: {NOT_AVAILABLE.lower()}"
        sign = "-" if value < 0 else ""
        value = abs(value)
        whole = value == value.to_integral_value()
        return f"{name}: {sign}{num(int(value) if whole else float(value))}"
    return {"Check": check.name, "Result": check.status,
            "Compared": f"{side(check.left_label, check.left)}  |  "
                        f"{side(check.right_label, check.right)}",
            "Note": check.note}


def draft_reply(case: Case, answer_text: str) -> str:
    """A short, polite message around the answer. Staff edit it before sending."""
    bill = case.record.level1
    words = [month_text(bill.bill_month) if bill.bill_month else "",
             provider_text(bill.provider) if bill.provider else ""]
    subject = " ".join(["your", *[w for w in words if w], "electricity bill"])
    if answer_text == FALLBACK:
        body = "We are checking the details on your bill and will get back to you."
    else:
        body = answer_text
    return (f"Dear Customer,\n\nThank you for contacting us about {subject}.\n\n{body}\n\n"
            "Please let us know if you have any other questions.\n\nKind regards,\nBill Helpdesk")


# ---------- generating from the screen ----------

def overwrite_warning(folder: Path, out_dir: Path) -> str:
    """Why writing here would replace the submission files with other bills' rows."""
    if Path(out_dir).resolve() != OUTPUT_DIR.resolve():
        return ""
    if set(find_bills(folder)) == set(expected_rows()[0]):
        return ""
    return ("These are not the 10 template bills, so they would replace the submission files "
            "in output/. Choose another output folder.")
