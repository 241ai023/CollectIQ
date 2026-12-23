"""Generate synthetic debtor report PDFs inside ``src/collectiq/resources/samples``."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pdfplumber
from reportlab.pdfgen.canvas import Canvas

from collectiq.core.config import DEMO_DATE
from collectiq.core.paths import get_samples_dir
from collectiq.database import connection, ledger
from collectiq.services import importer


def generate_samples(output_dir: Path | None = None) -> Path:
    """Create 1-month, 3-month, 6-month digital PDFs and a scanned 1-month image PDF."""
    samples_dir = output_dir or get_samples_dir()
    samples_dir.mkdir(parents=True, exist_ok=True)
    db = connection.connect(":memory:")
    try:
        ledger.seed(db, DEMO_DATE)
        for months, day_window in [(1, 30), (3, 91), (6, 183)]:
            cutoff = (DEMO_DATE - timedelta(days=day_window)).isoformat()
            rows = db.execute(
                """
                SELECT substr(trader, -1), id, issued, original_due, due, amount,
                       amount - remaining, coalesce(settled, '-')
                FROM balances
                WHERE issued >= ?
                ORDER BY issued, id
                """,
                (cutoff,),
            ).fetchall()
            pdf_path = samples_dir / f"{months}-month.pdf"
            canvas = Canvas(str(pdf_path), pagesize=(842, 595))
            for start in range(0, len(rows), 26):
                canvas.setFillColorRGB(0.90, 0.96, 0.98)
                canvas.rect(0, 555, 842, 40, fill=1, stroke=0)
                for row_idx, row in enumerate([importer.HEAD] + rows[start : start + 26]):
                    canvas.setFillColorRGB(0, 0, 0)
                    canvas.setFont("Courier-Bold", 12)
                    for x, value in zip([26, 104, 193, 315, 437, 556, 650, 708], row):
                        canvas.drawString(x, 570 - row_idx * 21, str(value))
                canvas.showPage()
            canvas.save()
    finally:
        db.close()

    with pdfplumber.open(samples_dir / "1-month.pdf") as doc:
        image = doc.pages[-1].to_image(resolution=240).original.convert("RGB")
        image.save(samples_dir / "scan.pdf", resolution=240)
    return samples_dir


if __name__ == "__main__":
    print("Generated samples in", generate_samples())
