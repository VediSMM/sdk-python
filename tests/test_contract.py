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

    assert manifest["contract_version"] == "1.13.0"
    assert (
        manifest["contract_sha256"]
        == "d9a35f79a469753c7a9f65a317bbde1b68a4254c642db2172e92f4827615d382"
    )
    assert manifest["operation_count"] == 117
    assert len(OPERATIONS) == 117
    assert sorted(OPERATIONS) == expected
    assert all(not operation.path.startswith("/admin") for operation in OPERATIONS.values())
    assert hashlib.sha256(raw).hexdigest() == (
        "0224b9f06ebcbd43bab424ee267957bbd1de2a3ffee8dbf427726960e674e130"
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
