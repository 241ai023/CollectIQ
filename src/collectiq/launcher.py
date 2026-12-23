"""Executable entry point supporting GUI launch, ``--audio``, and ``--verify`` modes."""

from __future__ import annotations

import json
import multiprocessing
import os
import sys
import tempfile
import traceback
from pathlib import Path


def audio(folder: str | Path) -> int:
    """Execute one local audio playback job described by ``request.json``."""
    from collectiq.services import voice

    target = Path(folder)
    job = target / "request.json"
    try:
        import winsound

        args = json.loads(job.read_bytes())
        job.unlink()
        result = voice.play(*args, winsound)
        code = 0
    except Exception as exc:
        result = f"Playback failed ({type(exc).__name__}). Check your sound output."
        code = 1
    (target / "response.txt").write_text(result, encoding="utf-8")
    return code


def verify() -> None:
    """Run an offline end-to-end smoke check using a disposable temporary database."""
    from PySide6.QtCore import QDate

    from collectiq import main
    from collectiq.ai import forecast
    from collectiq.core import paths
    from collectiq.core.config import DEMO_DATE
    from collectiq.database import connection, ledger
    from collectiq.services import alerts, exports, importer, voice

    if os.name == "nt":
        import winsound  # noqa: F401

        import win32com.client  # noqa: F401

    app = main.QApplication.instance() or main.QApplication([])
    app.setStyle("Fusion")
    with tempfile.TemporaryDirectory() as folder:
        db = connection.connect(Path(folder) / "verification.sqlite")
        try:
            ledger.seed(db, DEMO_DATE)
            importer.setup(db)
            importer.save(db, importer.extract(paths.get_sample_path("6-month.pdf"))[0])
            rows = ledger.get_report_rows(db, order_by="none")
            assert len(rows) == 637 and sum(r[5] - r[6] for r in rows) == 360000
            assert len(forecast.predict(rows, db)) == 7
            assert sum(r[2] == "Call preview" for r in alerts.check(db, DEMO_DATE)) == 3

            window = main.Window(db)
            window.role = "Admin"
            window.dashboard()
            window.timer.stop()
            view = window.pages.widget(0)
            view.anchor.setDate(QDate(DEMO_DATE.year, DEMO_DATE.month, DEMO_DATE.day))
            assert view.table.rowCount() == 7
            window.close()

            for ext in ("xlsx", "pdf"):
                output_file = Path(folder) / f"check.{ext}"
                exports.export(db, DEMO_DATE, output_file, "All reports")
                assert output_file.stat().st_size > 1000

            assert len(list(paths.get_demo_audio_dir().glob("*.wav"))) == 9
            assert voice.render("en", "Offline test").startswith(b"RIFF")
        finally:
            db.close()
    _ = app


def cli(argv: list[str] | None = None) -> int:
    """Dispatch CLI flags for audio worker, self-verification, or GUI startup."""
    multiprocessing.freeze_support()
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--audio"] and len(args) >= 2:
        return audio(args[1])
    if args[:1] == ["--verify"]:
        log_file = Path("CollectIQ-check.log")
        try:
            verify()
        except Exception:
            log_file.write_text(traceback.format_exc(), encoding="utf-8")
            return 1
        log_file.write_text(
            "PASS - local application and sample data verified",
            encoding="utf-8",
        )
        return 0
    from collectiq import main

    main.run()
    return 0


if __name__ == "__main__":
    sys.exit(cli())
