"""CSV, Excel (OpenPyXL), and PDF (ReportLab) export generation."""

from __future__ import annotations

import csv
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from collectiq.ai.evaluation import build_comparison_rows
from collectiq.ai.forecast import compute_portfolio, predict
from collectiq.core import settings
from collectiq.database import ledger
from collectiq.services import importer
from collectiq.utils.formatters import format_pdf_value, parse_inr
from collectiq.utils.validators import sanitize_spreadsheet_cell

clean = sanitize_spreadsheet_cell

_CURRENCY_HEADERS = {
    "Paid",
    "Total",
    "Balance",
    "First receipt",
    "Priority",
    "Balance INR",
    "Projected INR",
}

_PDF_FOOTNOTES = {
    "30-day settlements": (
        "Full balance on predicted settlement date. "
        "Unrated and past estimates excluded."
    ),
    "Model comparisons": (
        "Compare paired results within a run. "
        "Holdouts can differ between versions."
    ),
    "Collection priority": (
        "Priority uses outstanding balance multiplied by displayed late risk."
    ),
    "AI forecasts": (
        "Late risk refers to settlement after the due date. "
        "First receipt may arrive earlier."
    ),
}


def tables(
    db: sqlite3.Connection,
    start: date,
) -> dict[str, tuple[list[str], list[Any]]]:
    """Assemble all nine exportable report sections from local database state."""
    importer.setup(db)
    rows = ledger.get_report_rows(db, order_by="invoice")
    predictions = predict(rows, db)
    queue, cash, age = compute_portfolio(rows, predictions, start)

    output: dict[str, tuple[list[str], list[Any]]] = {
        "Invoices": (
            [
                "Trader", "Invoice", "Issued", "Original due",
                "Due", "Total", "Paid", "Paid on", "Balance",
            ],
            [(*row, row[5] - row[6]) for row in rows],
        ),
        "Ageing": (
            ["Ageing bucket", "Balance INR"],
            list(zip(importer.BANDS, age)),
        ),
        "AI forecasts": (
            [
                "Invoice", "Days late est.", "Settlement", "First receipt",
                "Late risk", "Band", "Recent six", "Mean delay",
            ],
            [[parse_inr(value) for value in row] for row in predictions],
        ),
        "Collection priority": (
            [
                "Trader", "Invoice", "Balance", "Due",
                "Settlement", "Risk", "Band", "Priority",
            ],
            [[parse_inr(value) for value in row] for row in queue],
        ),
        "30-day settlements": (
            ["Days from start", "Projected INR"],
            list(zip(["0-6", "7-13", "14-20", "21-29"], cash)),
        ),
        "Notifications": (
            ["Logged", "Invoice", "Due", "Action", "Balance", "Risk", "Read"],
            ledger.fetch_table_desc(
                db,
                "reminder_log",
                ("created", "invoice", "due", "kind", "balance", "band", "seen"),
            ),
        ),
        "Local voice": (
            ["Local time", "Preview date", "Invoice", "Language", "Result", "Seconds"],
            ledger.fetch_table_desc(
                db,
                "audio_demo",
                ("played", "preview_date", "invoice", "language", "status", "seconds"),
            ),
        ),
        "Keypad and trial": (
            ["UTC", "Invoice", "Language", "Mode", "State", "Response", "Seconds"],
            ledger.fetch_table_desc(
                db,
                "phone_tests",
                ("stamp", "invoice", "language", "mode", "state", "reply", "seconds"),
            ),
        ),
        "Model comparisons": (
            ["Run", "Delay MAE days", "Late accuracy (0-1)", "Brier"],
            build_comparison_rows(db),
        ),
    }
    return output


def _write_csv(path: str | Path, head: list[str], rows: list[Any]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(head)
        writer.writerows([clean(value) for value in row] for row in rows)


def _write_xlsx(
    path: str | Path,
    subtitle: str,
    items: dict[str, tuple[list[str], list[Any]]],
) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)
    header_font = Font(color="FFFFFF", bold=True)
    header_fill = PatternFill("solid", fgColor="183650")

    for name, (head, rows) in items.items():
        sheet = book.create_sheet(name)
        sheet.append([subtitle])
        sheet.merge_cells(
            start_row=1,
            end_row=1,
            start_column=1,
            end_column=len(head),
        )
        sheet.append(head)
        for row in rows:
            sheet.append([clean(value) for value in row])
        sheet.freeze_panes = "B3"
        sheet.auto_filter.ref = f"A2:{get_column_letter(len(head))}{len(rows) + 2}"
        for col_index, header in enumerate(head, 1):
            col_letter = get_column_letter(col_index)
            max_cell_len = max(
                [len(str(row[col_index - 1])) + 3 for row in rows] + [len(header) + 3]
            )
            sheet.column_dimensions[col_letter].width = max(21, 96 // len(head), max_cell_len)
            cell = sheet.cell(2, col_index)
            cell.font = header_font
            cell.fill = header_fill
            if header in _CURRENCY_HEADERS:
                for row_index in range(3, len(rows) + 3):
                    sheet.cell(row_index, col_index).number_format = "#,##0.00"
    book.save(path)


def _write_pdf(
    path: str | Path,
    selection: str,
    subtitle: str,
    items: dict[str, tuple[list[str], list[Any]]],
) -> None:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    width, _ = landscape(A4)
    canvas = Canvas(str(path), pagesize=landscape(A4))
    canvas.setTitle("CollectIQ | " + selection)

    for name, (head, rows) in items.items():
        for offset in range(0, max(1, len(rows)), 23):
            canvas.setFillColorRGB(0.09, 0.20, 0.32)
            canvas.setFont("Helvetica-Bold", 19)
            canvas.drawString(30, 552, name)
            canvas.setFont("Helvetica", 10)
            canvas.drawString(30, 530, subtitle)
            page_rows = rows[offset : offset + 23]
            col_widths = [
                max(stringWidth(format_pdf_value(cell), "Helvetica-Bold", 9) for cell in column)
                + 14
                for column in zip(head, *page_rows)
            ]
            total_width = sum(col_widths)
            for row_idx, row in enumerate([head] + page_rows):
                y = 495 - row_idx * 19
                if row_idx == 0:
                    bg_rgb = (0.07, 0.39, 0.4)
                elif row_idx % 2:
                    bg_rgb = (0.93, 0.96, 0.98)
                else:
                    bg_rgb = (1, 1, 1)
                canvas.setFillColorRGB(*bg_rgb)
                canvas.rect(30, y, width - 60, 19, fill=1, stroke=0)
                canvas.setFillColorRGB(*((1, 1, 1) if row_idx == 0 else (0.09, 0.2, 0.32)))
                x = 30
                font_name = "Helvetica" if row_idx else "Helvetica-Bold"
                for cell, size in zip(row, col_widths):
                    cell_width = (width - 60) * size / total_width
                    label = format_pdf_value(cell)
                    font_size = min(
                        9,
                        9 * (cell_width - 9) / max(1, stringWidth(label, font_name, 9)),
                    )
                    canvas.setFont(font_name, font_size)
                    canvas.drawString(x + 4, y + 6, label)
                    x += cell_width
            if not rows:
                canvas.drawString(35, 470, "No records yet")
            canvas.setFont("Helvetica", 9)
            footnote = _PDF_FOOTNOTES.get(name, f"Internal use only   /   {len(rows)} records")
            canvas.drawString(30, 25, footnote)
            canvas.drawRightString(width - 30, 25, f"Page {canvas.getPageNumber()}")
            canvas.showPage()
    canvas.save()


def export(
    db: sqlite3.Connection,
    start: date,
    path: str | Path,
    selection: str,
) -> None:
    """Export one or all report sections to CSV, Excel (``.xlsx``), or PDF."""
    items = tables(db, start)
    if selection != "All reports":
        items = {selection: items[selection]}
    ext = Path(path).suffix.lower()
    active_version = settings.prefs(db)["active"]
    subtitle = (
        f"CollectIQ   /   Model v{active_version}   /   INR   /   "
        f"Window starts {start}   /   Current balances, synthetic base"
    )
    if ext == ".csv":
        if len(items) != 1:
            raise ValueError("Choose one report for CSV.")
        head, rows = next(iter(items.values()))
        _write_csv(path, head, rows)
    elif ext == ".xlsx":
        _write_xlsx(path, subtitle, items)
    elif ext == ".pdf":
        _write_pdf(path, selection, subtitle, items)
    else:
        raise ValueError("Select PDF, XLSX or CSV.")
