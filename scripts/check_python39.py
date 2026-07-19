from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    for directory in (ROOT / "src", ROOT / "tests", ROOT / "examples", ROOT / "scripts"):
        for path in directory.rglob("*.py"):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=9)


if __name__ == "__main__":
    main()
