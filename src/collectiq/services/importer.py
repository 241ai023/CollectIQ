"""PDF extraction, optional Tesseract OCR, validation, ageing, and batch saving."""

from __future__ import annotations

import io
import shutil
import sqlite3
import subprocess
from datetime import date
from pathlib import Path
from typing import Iterable, Sequence

import pdfplumber

from collectiq.ai.forecast import compute_ageing
from collectiq.core.config import AGEING_BANDS, REPORT_HEADER
from collectiq.database import ledger
from collectiq.database.schema import ensure_report_tables
from collectiq.utils.validators import validate_invoice_rows

HEAD = REPORT_HEADER
BANDS = AGEING_BANDS

_WINDOWS_TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
_OCR_WHITELIST = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-"


def scan(page: pdfplumber.page.Page) -> str:
    """Run Tesseract OCR on a PDF page rendered at 240 DPI."""
    executable = shutil.which("tesseract") or str(_WINDOWS_TESSERACT_PATH)
    if not Path(executable).exists():
        raise ValueError(
            "Scanned PDF requires Tesseract with English data. See README."
        )
    buffer = io.BytesIO()
    page.to_image(resolution=240).original.save(buffer, format="PNG")
    result = subprocess.run(
        [
            executable,
            "stdin",
            "stdout",
            "--psm",
            "6",
            "-c",
            f"tessedit_char_whitelist={_OCR_WHITELIST}",
        ],
        input=buffer.getvalue(),
        capture_output=True,
        check=True,
        timeout=90,
    )
    return result.stdout.decode()


def extract(path: str | Path) -> tuple[list[list[str]], bool]:
    """Extract tabular invoice rows from a digital or scanned debtor report PDF."""
    rows: list[list[str]] = []
    scanned = False
    with pdfplumber.open(path) as document:
        for page_number, page in enumerate(document.pages, 1):
            text = page.extract_text() or ""
            if not text.strip():
                scanned = True
                text = scan(page)
            lines = [line.split() for line in text.splitlines() if line.strip()]
            header_mismatch = (
                not lines or " ".join(lines[0]).lower() != " ".join(HEAD).lower()
            )
            if header_mismatch or len(lines) < 2:
                raise ValueError(
                    f"Page {page_number} does not match the sample header or has no data."
                )
            for line in lines[1:]:
                if len(line) != 8:
                    raise ValueError(
                        f"Page {page_number} has a broken row. Check source or rescan. "
                        + " ".join(line)
                    )
                if scanned and line[0] == "Cc" and line[1].startswith(("Cc-", "C-")):
                    line[0] = "C"
                    if line[1].startswith("Cc-"):
                        line[1] = line[1][1:].upper()
                rows.append(line)
    if not rows:
        raise ValueError("Empty report")
    return rows, scanned


def validate(
    rows: Iterable[Sequence[str]],
) -> list[tuple[str, str, str, str, str, int, int, str]]:
    """Validate and deduplicate extracted report rows."""
    return validate_invoice_rows(rows)


def setup(db: sqlite3.Connection) -> None:
    """Ensure the ``report_rows`` table exists."""
    ensure_report_tables(db)


def save(
    db: sqlite3.Connection,
    rows: Sequence[Sequence[str]],
) -> tuple[int, int]:
    """Validate and save imported rows atomically, returning ``(added, skipped)``."""
    records = validate(rows)
    added = ledger.save_report_records(db, records)
    return added, len(rows) - added


def ageing(records: Sequence[tuple], today: date) -> list[int]:
    """Compute overdue balance ageing sums across the five report bands."""
    return compute_ageing(records, today)
