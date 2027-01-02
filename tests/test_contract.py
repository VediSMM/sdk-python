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

    assert manifest["contract_version"] == "1.20.0"
    assert (
        manifest["contract_sha256"]
        == "1bc1a3bc9b419509a78feac30e177260600c4b70338ca84c14ffeccb5a47ed28"
    )
    assert manifest["operation_count"] == 126
    assert len(OPERATIONS) == 126
    assert sorted(OPERATIONS) == expected
    assert all(not operation.path.startswith("/admin") for operation in OPERATIONS.values())
    assert hashlib.sha256(raw).hexdigest() == (
        "583fc0fdc2ee2a3da26ebdd6caa89389a51a8e3a561abfc2bda8890ea667a85c"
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
