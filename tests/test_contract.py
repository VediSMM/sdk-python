from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import get_args

from vedismm.operations import OPERATIONS, Capability


def test_publishes_every_canonical_operation_and_no_admin_operation() -> None:
    path = Path(__file__).parents[1] / "contract/sdk-operations.json"
    raw = path.read_bytes()
    manifest = json.loads(raw)
    expected = sorted(operation["operation_id"] for operation in manifest["operations"])

    assert manifest["contract_version"] == "1.18.0"
    assert (
        manifest["contract_sha256"]
        == "75931a4ec965531ce1c31e5870fa7258b7828af066a5f7b2dd5e847f95c453c0"
    )
    assert manifest["operation_count"] == 119
    assert len(OPERATIONS) == 119
    assert sorted(OPERATIONS) == expected
    assert all(not operation.path.startswith("/admin") for operation in OPERATIONS.values())
    assert hashlib.sha256(raw).hexdigest() == (
        "ac6d216a2a5e48b6120e6469e812bd152aee68c9b8b8822fdfa549480317c919"
    )


def test_preserves_tracking_protocol_metadata_and_generic_capability_enum() -> None:
    assert get_args(Capability) == (
        "authenticated",
        "etag_response",
        "idempotency_key",
        "optimistic_concurrency",
        "cursor_pagination",
        "multipart_upload",
        "binary_response",
        "async_job",
        "service_unavailable",
    )
    assert OPERATIONS["createTrackingLink"].capabilities == (
        "authenticated",
        "etag_response",
        "idempotency_key",
        "service_unavailable",
    )
    assert OPERATIONS["disableTrackingLink"].capabilities == (
        "authenticated",
        "etag_response",
        "optimistic_concurrency",
        "service_unavailable",
    )
    assert OPERATIONS["listTrackingAnalyticsLinks"].capabilities == (
        "authenticated",
        "cursor_pagination",
        "service_unavailable",
    )
    assert OPERATIONS["getTrackingAnalyticsGeo"].scopes == ("tracking:read",)
