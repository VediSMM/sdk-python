from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "contract/sdk-operations.json"
OUTPUT = ROOT / "src/vedismm/operations.py"


def render() -> str:
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    if (
        manifest["schema_version"] != "1.0.0"
        or manifest["contract_version"] != "1.16.0"
        or manifest["contract_sha256"]
        != "055b1d0b9f4b8614c582684f49efd04224c3d51b30857bd6077a79980d4724fc"
        or manifest["operation_count"] != 118
    ):
        raise RuntimeError("unsupported SDK operation manifest")
    operations = sorted(manifest["operations"], key=lambda item: item["operation_id"])
    operation_ids = ",\n    ".join(repr(item["operation_id"]) for item in operations)
    lines = [
        "# Generated from contract/sdk-operations.json by scripts/sync_operations.py.",
        "# The transport and public service API remain hand-written.",
        "from __future__ import annotations",
        "",
        "from collections.abc import Mapping",
        "from dataclasses import dataclass",
        "from types import MappingProxyType",
        "from typing import Literal",
        "",
        "Capability = Literal[",
        '    "authenticated",',
        '    "etag_response",',
        '    "idempotency_key",',
        '    "optimistic_concurrency",',
        '    "cursor_pagination",',
        '    "multipart_upload",',
        '    "binary_response",',
        '    "async_job",',
        '    "service_unavailable",',
        "]",
        "",
        "OperationId = Literal[",
        f"    {operation_ids}",
        "]",
        "",
        "@dataclass(frozen=True)",
        "class Operation:",
        "    method: str",
        "    path: str",
        "    tag: str",
        "    authenticated: bool",
        "    scopes: tuple[str, ...]",
        "    request_content_types: tuple[str, ...]",
        "    response_statuses: tuple[str, ...]",
        "    capabilities: tuple[Capability, ...]",
        "",
        "_OPERATIONS: dict[OperationId, Operation] = {",
    ]
    for operation in operations:
        if operation["path"].startswith("/admin"):
            raise RuntimeError(f"administrative operation rejected: {operation['operation_id']}")
        lines.extend(
            [
                f"    {operation['operation_id']!r}: Operation(",
                f"        method={operation['method']!r},",
                f"        path={operation['path']!r},",
                f"        tag={operation['tag']!r},",
                f"        authenticated={operation['authenticated']!r},",
                f"        scopes={tuple(operation['scopes'])!r},",
                f"        request_content_types={tuple(operation['request_content_types'])!r},",
                f"        response_statuses={tuple(operation['response_statuses'])!r},",
                f"        capabilities={tuple(operation['capabilities'])!r},",
                "    ),",
            ]
        )
    lines.extend(
        [
            "}",
            "OPERATIONS: Mapping[OperationId, Operation] = MappingProxyType(_OPERATIONS)",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    temporary = OUTPUT.with_name(f"operations.tmp-{os.getpid()}.py")
    temporary.write_text(render(), encoding="utf-8")
    subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--quiet", str(temporary)],
        check=True,
    )
    expected = temporary.read_text(encoding="utf-8")
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        temporary.unlink()
        if current != expected:
            raise SystemExit("src/vedismm/operations.py is stale; run scripts/sync_operations.py")
        return
    temporary.replace(OUTPUT)


if __name__ == "__main__":
    main()
