"""Read the applicants CSV from a Google Form export."""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import IO

from .errors import TeamformError
from .models import COMFORT_TOOLS, Applicant

# Canonical field -> header text as it appears in the form export.
HEADERS = {
    "timestamp": "Timestamp",
    "name": "Full Name",
    "email": "UCSD Email",
    "year": "Year",
    "skills": "What kind of relevant technical skills do you have (Keep it short, ex: Python, TensorFlow, XGBoost, etc.)",
    "interest": "What applications of AI interest you?",
    "ideal": "What is your ideal AI Project?",
    "python": "How comfortable are you with Python?",
    "scikit-learn": "How comfortable are you with Sci-Kit Learn?",
    "pytorch": "How comfortable are you with PyTorch?",
    "tensorflow": "How comfortable are you with TensorFlow?",
}

_TIMESTAMP_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%m/%d/%Y %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%m/%d/%Y %H:%M",
)


def normalize_header(text: str) -> str:
    """Trim and collapse repeated whitespace; compare case-insensitively."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def _split_skills(text: str) -> tuple[str, ...]:
    parts = re.split(r"[,;/\n]+", text.casefold())
    return tuple(p.strip() for p in parts if p.strip())


def _parse_timestamp(text: str, line: int) -> datetime:
    text = text.strip()
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise TeamformError(f"Row {line}: cannot read Timestamp {text!r}")


def _parse_comfort(text: str, tool: str, line: int) -> int:
    try:
        value = int(text.strip())
    except ValueError:
        value = 0
    if not 1 <= value <= 5:
        raise TeamformError(
            f"Row {line}: comfort with {tool} must be an integer 1-5, got {text!r}"
        )
    return value


def _column_map(fieldnames: list[str] | None) -> dict[str, str]:
    """Map canonical field -> actual header in the file."""
    if not fieldnames:
        raise TeamformError("Applicants CSV is empty (no header row)")
    by_norm = {normalize_header(h): h for h in fieldnames if h is not None}
    columns, missing = {}, []
    for field, header in HEADERS.items():
        actual = by_norm.get(normalize_header(header))
        if actual is None:
            missing.append(header)
        else:
            columns[field] = actual
    if missing:
        raise TeamformError(
            "Applicants CSV is missing required column(s): " + "; ".join(missing)
        )
    return columns


def read_applicants(handle: IO[str]) -> list[Applicant]:
    """Parse applicants; repeated UCSD Emails keep the latest Timestamp.

    The result is sorted by UCSD Email so everything downstream is deterministic.
    """
    reader = csv.DictReader(handle)
    columns = _column_map(reader.fieldnames)
    latest: dict[str, Applicant] = {}
    for line, row in enumerate(reader, start=2):
        get = lambda field: (row.get(columns[field]) or "").strip()  # noqa: E731
        email = get("email").casefold()
        if not email:
            raise TeamformError(f"Row {line}: UCSD Email is empty")
        applicant = Applicant(
            email=email,
            name=get("name"),
            year=get("year"),
            skills=_split_skills(get("skills")),
            interest_text=get("interest").casefold(),
            ideal_text=get("ideal").casefold(),
            comfort={t: _parse_comfort(get(t), t, line) for t in COMFORT_TOOLS},
            timestamp=_parse_timestamp(get("timestamp"), line),
        )
        previous = latest.get(email)
        if previous is None or applicant.timestamp >= previous.timestamp:
            latest[email] = applicant
    return [latest[email] for email in sorted(latest)]


def load_applicants(path: str | Path) -> list[Applicant]:
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            return read_applicants(handle)
    except FileNotFoundError:
        raise TeamformError(f"Applicants file not found: {path}") from None
