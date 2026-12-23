"""Build the standalone CollectIQ executable with PyInstaller and verify it offline."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def ensure_icon(icon_path: Path, regenerate: bool = False) -> Path:
    """Create the CollectIQ ``.ico`` file if missing or explicitly regenerated."""
    if icon_path.exists() and not regenerate:
        return icon_path
    icon_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 255, 255), radius=58, fill="#27c8b1")
    for x, y in [(52, 137), (106, 95), (160, 53)]:
        draw.rounded_rectangle((x, y, x + 36, 202), radius=9, fill="#10253d")
    image.save(icon_path)
    return icon_path


def build(regenerate_icon: bool = False) -> Path:
    """Run PyInstaller against ``src/collectiq/launcher.py`` and run ``--verify``."""
    repo_root = Path(__file__).resolve().parent.parent
    src_dir = repo_root / "src"
    resources_dir = src_dir / "collectiq" / "resources"
    icon_path = ensure_icon(resources_dir / "icons" / "CollectIQ.ico", regenerate=regenerate_icon)
    launcher_path = src_dir / "collectiq" / "launcher.py"

    data_mappings = [
        (resources_dir / "models" / "model.npz", "collectiq/resources/models"),
        (resources_dir / "models" / "metrics.json", "collectiq/resources/models"),
        (resources_dir / "icons" / "CollectIQ.ico", "collectiq/resources/icons"),
        (resources_dir / "samples", "collectiq/resources/samples"),
        (resources_dir / "demo_audio", "collectiq/resources/demo_audio"),
    ]

    opts = [
        "--onedir",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--name", "CollectIQ",
        "--paths", str(src_dir),
        "--specpath", str(repo_root / "build"),
        "--icon", str(icon_path),
        "--collect-all", "espeakng_loader",
        "--collect-all", "pypdfium2_raw",
        "--collect-data", "reportlab",
    ]
    for source, destination in data_mappings:
        opts += ["--add-data", f"{source}{os.pathsep}{destination}"]
    if os.name == "nt":
        opts += [
            "--hidden-import", "win32timezone",
            "--hidden-import", "pythoncom",
            "--hidden-import", "pywintypes",
        ]

    subprocess.run(
        [sys.executable, "-m", "PyInstaller", *opts, str(launcher_path)],
        cwd=repo_root,
        check=True,
    )
    exe_name = "CollectIQ.exe" if os.name == "nt" else "CollectIQ"
    executable = repo_root / "dist" / "CollectIQ" / exe_name
    subprocess.run([str(executable), "--verify"], cwd=repo_root, check=True, timeout=180)
    print("Verified", executable)
    return executable


if __name__ == "__main__":
    build(regenerate_icon="--regenerate-icon" in sys.argv[1:])
