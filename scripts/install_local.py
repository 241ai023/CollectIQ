"""Per-user local Windows installation script from the repository source layout."""

from __future__ import annotations

import datetime
import os
import shutil
import sqlite3
import struct
import subprocess
import sys
import venv
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _backup_existing_database(db_path: Path) -> None:
    if not db_path.exists():
        return
    stamp = datetime.datetime.now().strftime("before-RC1-%Y%m%d-%H%M%S-%f.sqlite")
    out = db_path.with_name(stamp)
    source = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
    backup = sqlite3.connect(out)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()
    print("Backup:", out)


def install() -> None:
    """Install CollectIQ into ``%LOCALAPPDATA%\\Programs\\CollectIQ-Source-RC1``."""
    if os.name != "nt" or sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise SystemExit("Requires Windows and Python 3.12 x64")

    root = _repo_root()
    base = Path(os.environ["LOCALAPPDATA"])
    target_dir = base / "Programs" / "CollectIQ-Source-RC1"
    _backup_existing_database(base / "CollectIQ" / "demo.sqlite")

    target_dir.mkdir(exist_ok=True, parents=True)
    if target_dir.resolve() != root:
        for folder_name in ("src", "scripts", "deployment", "docs"):
            shutil.copytree(root / folder_name, target_dir / folder_name, dirs_exist_ok=True)
        for filename in (
            "pyproject.toml",
            "requirements.txt",
            "trial-requirements.txt",
            "README.md",
            "Start.bat",
            "Install.bat",
            "Build-Windows.bat",
        ):
            src_file = root / filename
            if src_file.exists():
                shutil.copy2(src_file, target_dir / filename)

    env_dir = target_dir / ".venv"
    venv.create(env_dir, with_pip=True)
    python_exe = env_dir / "Scripts" / "python.exe"
    subprocess.run(
        [str(python_exe), "-m", "pip", "install", "-r", "requirements.txt", "-r", "trial-requirements.txt"],
        cwd=target_dir,
        check=True,
    )
    subprocess.run(
        [str(python_exe), "-m", "pip", "install", "-e", ".", "--no-deps", "--no-build-isolation"],
        cwd=target_dir,
        check=True,
    )
    subprocess.run(
        [str(python_exe), "-m", "collectiq.launcher", "--verify"],
        cwd=target_dir,
        check=True,
    )
    subprocess.run(
        [str(python_exe), str(target_dir / "scripts" / "install_local.py"), "--shortcuts"],
        cwd=target_dir,
        check=True,
    )


def shortcuts() -> None:
    """Create Desktop and Start Menu shortcuts pointing to the installed ``.venv``."""
    from win32com.client import Dispatch
    from win32com.shell import shell as folders
    from win32com.shell import shellcon

    shell = Dispatch("WScript.Shell")
    root = _repo_root()
    icon_path = root / "src" / "collectiq" / "resources" / "icons" / "CollectIQ.ico"
    pythonw = root / ".venv" / "Scripts" / "pythonw.exe"
    for special in (shellcon.CSIDL_DESKTOPDIRECTORY, shellcon.CSIDL_PROGRAMS):
        target = Path(folders.SHGetFolderPath(0, special, None, 0)) / "CollectIQ RC1.lnk"
        link = shell.CreateShortcut(str(target))
        link.TargetPath = str(pythonw)
        link.Arguments = "-m collectiq"
        link.WorkingDirectory = str(root)
        link.IconLocation = f"{icon_path},0"
        link.Save()


if __name__ == "__main__":
    if sys.argv[1:] == ["--shortcuts"]:
        shortcuts()
    else:
        install()
