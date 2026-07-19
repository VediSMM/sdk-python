from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "build", "dist"}
PATTERNS = {
    "local absolute path": re.compile(r"/(?:Users|home)/[^/\s]+/"),
    "GitHub credential": re.compile(r"(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "JWT-like credential": re.compile(
        r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    ),
}


def main() -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in EXCLUDED for part in path.parts):
            continue
        if path.suffix not in {".py", ".pyi", ".md", ".toml", ".yml", ".yaml", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                raise SystemExit(f"possible {label} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
