from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src/vedismm/services.pyi"
sys.path.insert(0, str(ROOT / "src"))

from vedismm.services import SERVICE_OPERATIONS  # noqa: E402


def _class_name(service: str) -> str:
    return "".join(part.title() for part in service.split("_"))


def render() -> str:
    lines = [
        "# Generated from the hand-written SERVICE_OPERATIONS catalog.",
        "# Run scripts/sync_service_stubs.py after changing the public service surface.",
        "from __future__ import annotations",
        "",
        "from collections.abc import Awaitable, Mapping",
        "from typing import Any",
        "",
        "from .client import AsyncVediSMMClient, VediSMMClient",
        "from .types import ApiResult",
        "",
        "SERVICE_OPERATIONS: Mapping[str, Mapping[str, str]]",
        "",
    ]
    for service, methods in SERVICE_OPERATIONS.items():
        name = _class_name(service)
        lines.append(f"class _{name}Service:")
        for method in methods:
            lines.append(f"    def {method}(self, **kwargs: Any) -> ApiResult[Any]: ...")
        lines.append("")
        lines.append(f"class _Async{name}Service:")
        for method in methods:
            lines.append(
                f"    def {method}(self, **kwargs: Any) -> Awaitable[ApiResult[Any]]: ..."
            )
        lines.append("")

    lines.append("class VediSMM(VediSMMClient):")
    for service in SERVICE_OPERATIONS:
        lines.append(f"    {service}: _{_class_name(service)}Service")
    lines.append("")
    lines.append("class AsyncVediSMM(AsyncVediSMMClient):")
    for service in SERVICE_OPERATIONS:
        lines.append(f"    {service}: _Async{_class_name(service)}Service")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    temporary = OUTPUT.with_name(f"services.tmp-{os.getpid()}.pyi")
    temporary.write_text(render(), encoding="utf-8", newline="\n")
    subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--quiet", str(temporary)],
        check=True,
    )
    expected = temporary.read_text(encoding="utf-8")
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        temporary.unlink()
        if current != expected:
            raise SystemExit("src/vedismm/services.pyi is stale; run scripts/sync_service_stubs.py")
        return
    temporary.replace(OUTPUT)


if __name__ == "__main__":
    main()
