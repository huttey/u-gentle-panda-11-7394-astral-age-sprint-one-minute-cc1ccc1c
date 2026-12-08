"""Hand the judge the eight-still sheet from the Astral Age pilot."""

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHEET = HERE / "keyframes.jpg"


def destination() -> Path:
    folder = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "entry.png"


def main() -> None:
    if not SHEET.is_file():
        raise SystemExit(f"missing sheet: {SHEET}")
    target = destination()
    shutil.copyfile(SHEET, target)
    print(target)


if __name__ == "__main__":
    main()
