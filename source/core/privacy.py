"""Scan outgoing text for personal identifiers (SPEC section 7, step 4).

This finds numbers and labels that look like identifiers. It cannot recognise a
name or an address; those are covered on the bills and the prompts forbid them.
"""
import re

PATTERNS = {
    "CNIC number": r"\b\d{5}-\d{7}-\d\b",
    "phone number": r"(?<!\d)(?:\+92|0)3\d{2}[- ]?\d{7}(?!\d)",
    # No bill amount or reading has this many digits without a separator.
    "long account-like number": r"(?<![\d.,])\d{10,}(?![\d])",
    "grouped reference number": r"(?<![\d.,])\d{2}[ -]\d{5}[ -]\d{7}(?!\d)",
    "labelled account or meter number":
        r"\b(?:account|consumer|reference|contract|invoice|meter|customer)\s*"
        r"(?:no\.?|number|id|#)\s*[:\-]?\s*[A-Z]{0,3}[- ]?\d{4,}",
}


def find_identifiers(text: str) -> list[str]:
    """The kinds of identifier found in the text. Empty means none were seen."""
    return [kind for kind, pattern in PATTERNS.items() if re.search(pattern, text or "", re.I)]
