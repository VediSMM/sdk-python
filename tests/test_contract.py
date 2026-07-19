from __future__ import annotations

import json
from pathlib import Path

from vedismm.operations import OPERATIONS


def test_publishes_every_canonical_operation_and_no_admin_operation() -> None:
    manifest = json.loads((Path(__file__).parents[1] / "contract/sdk-operations.json").read_text())
    expected = sorted(operation["operation_id"] for operation in manifest["operations"])

    assert manifest["operation_count"] == 83
    assert len(OPERATIONS) == 83
    assert sorted(OPERATIONS) == expected
    assert all(not operation.path.startswith("/admin") for operation in OPERATIONS.values())
