from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "README.md": ("Installation", "Errors", "tracking_links", "tracking_analytics", "README.ru.md"),
    "README.ru.md": ("Установка", "Ошибки", "tracking_links", "tracking_analytics", "README.md"),
    "docs/en/guide.md": (
        "Authentication",
        "Idempotency",
        "Tracking links",
        "Tracking analytics",
        "GeoJSON",
        "Webhooks",
    ),
    "docs/ru/guide.md": (
        "Аутентификация",
        "Идемпотентность",
        "Трекинговые ссылки",
        "Трекинговая аналитика",
        "GeoJSON",
        "Webhook",
    ),
    "CHANGELOG.md": ("0.2.0", "Tracking links", "Tracking analytics"),
    "SECURITY.md": ("support@vedismm.ru",),
    "CONTRIBUTING.md": ("pytest",),
    "LICENSE": ("MIT License",),
}


def main() -> None:
    for relative, markers in REQUIRED.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"required documentation file is missing: {relative}")
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                raise SystemExit(f"{relative} is missing required section: {marker}")

    example = ROOT / "examples/quickstart.py"
    ast.parse(example.read_text(encoding="utf-8"), filename=str(example), feature_version=9)


if __name__ == "__main__":
    main()
