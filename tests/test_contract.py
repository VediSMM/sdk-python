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

    assert manifest["contract_version"] == "1.6.0"
    assert (
        manifest["contract_sha256"]
        == "3417870e24504ebb954be9b4b79d60502cb06a23be85e564def468a4cb91601f"
    )
    assert manifest["operation_count"] == 108
    assert len(OPERATIONS) == 108
    assert sorted(OPERATIONS) == expected
    assert all(not operation.path.startswith("/admin") for operation in OPERATIONS.values())
    assert hashlib.sha256(raw).hexdigest() == (
        "78e873e24d95b4ae900dd20cc37711275f923e48ac7e725bd435b4d12306b1f6"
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
