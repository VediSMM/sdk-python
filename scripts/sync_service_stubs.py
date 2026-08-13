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
        "from collections.abc import AsyncIterator, Awaitable, Iterator, Mapping",
        "from typing import Any",
        "",
        "from .client import AsyncVediSMMClient, VediSMMClient",
        "from .types import (",
        "    ApiResult,",
        "    TrackingAnalyticsGeoResponse,",
        "    TrackingAnalyticsLinkListResponse,",
        "    TrackingAnalyticsLinkRow,",
        "    TrackingAnalyticsPostListResponse,",
        "    TrackingAnalyticsPostRow,",
        "    TrackingAnalyticsSourceListResponse,",
        "    TrackingAnalyticsSourceRow,",
        "    TrackingAnalyticsSummaryResponse,",
        "    TrackingAnalyticsTimeseriesResponse,",
        "    TrackingLink,",
        "    TrackingLinkCreateRequest,",
        "    TrackingLinkListResponse,",
        "    TrackingLinkResponse,",
        "    TrackingNetwork,",
        ")",
        "",
        "SERVICE_OPERATIONS: Mapping[str, Mapping[str, str]]",
        "",
    ]
    for service, methods in SERVICE_OPERATIONS.items():
        name = _class_name(service)
        if service == "tracking_links":
            lines.extend(_tracking_links_stub(async_=False))
            lines.extend(_tracking_links_stub(async_=True))
            continue
        if service == "tracking_analytics":
            lines.extend(_tracking_analytics_stub(async_=False))
            lines.extend(_tracking_analytics_stub(async_=True))
            continue
        lines.append(f"class _{name}Service:")
        for method in methods:
            lines.append(f"    def {method}(self, **kwargs: Any) -> ApiResult[Any]: ...")
        lines.append("")
        lines.append(f"class _Async{name}Service:")
        for method in methods:
            lines.append(f"    def {method}(self, **kwargs: Any) -> Awaitable[ApiResult[Any]]: ...")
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


def _tracking_links_stub(*, async_: bool) -> list[str]:
    prefix = "_Async" if async_ else "_"
    result_prefix = "Awaitable[" if async_ else ""
    result_suffix = "]" if async_ else ""
    iterator = "AsyncIterator" if async_ else "Iterator"
    return [
        f"class {prefix}TrackingLinksService:",
        "    def create(",
        "        self, request: TrackingLinkCreateRequest, *, idempotency_key: str,",
        "        headers: Mapping[str, str] | None = ..., timeout: float | None = ...",
        f"    ) -> {result_prefix}ApiResult[TrackingLinkResponse]{result_suffix}: ...",
        "    def list(",
        "        self, *, cursor: str | None = ..., limit: int | None = ...,",
        "        headers: Mapping[str, str] | None = ..., timeout: float | None = ...",
        f"    ) -> {result_prefix}ApiResult[TrackingLinkListResponse]{result_suffix}: ...",
        "    def iterate(",
        "        self, *, cursor: str | None = ..., limit: int | None = ...,",
        "        headers: Mapping[str, str] | None = ..., timeout: float | None = ...",
        f"    ) -> {iterator}[TrackingLink]: ...",
        "    def get(",
        "        self, id: int, *, headers: Mapping[str, str] | None = ...,",
        "        timeout: float | None = ...",
        f"    ) -> {result_prefix}ApiResult[TrackingLinkResponse]{result_suffix}: ...",
        "    def disable(",
        "        self, id: int, *, if_match: str, headers: Mapping[str, str] | None = ...,",
        "        timeout: float | None = ...",
        f"    ) -> {result_prefix}ApiResult[TrackingLinkResponse]{result_suffix}: ...",
        "    def archive(",
        "        self, id: int, *, if_match: str, headers: Mapping[str, str] | None = ...,",
        "        timeout: float | None = ...",
        f"    ) -> {result_prefix}ApiResult[TrackingLinkResponse]{result_suffix}: ...",
        "",
    ]


def _tracking_analytics_stub(*, async_: bool) -> list[str]:
    prefix = "_Async" if async_ else "_"
    result_prefix = "Awaitable[" if async_ else ""
    result_suffix = "]" if async_ else ""
    iterator = "AsyncIterator" if async_ else "Iterator"
    lines = [f"class {prefix}TrackingAnalyticsService:"]
    common = (
        "self, *, from_date: str, to_date: str, link_id: int | None = ..., "
        "post_id: int | None = ..., network: TrackingNetwork | None = ..., "
        "headers: Mapping[str, str] | None = ..., timeout: float | None = ..."
    )
    page = common.replace(
        "headers: Mapping", "cursor: str | None = ..., limit: int | None = ..., headers: Mapping"
    )
    for method, response in (
        ("summary", "TrackingAnalyticsSummaryResponse"),
        ("timeseries", "TrackingAnalyticsTimeseriesResponse"),
        ("links", "TrackingAnalyticsLinkListResponse"),
        ("posts", "TrackingAnalyticsPostListResponse"),
        ("sources", "TrackingAnalyticsSourceListResponse"),
        ("geo", "TrackingAnalyticsGeoResponse"),
    ):
        signature = page if method in {"links", "posts", "sources"} else common
        definition = (
            f"    def {method}({signature}) -> "
            f"{result_prefix}ApiResult[{response}]{result_suffix}: ..."
        )
        lines.append(definition)
    for method, row in (
        ("iter_links", "TrackingAnalyticsLinkRow"),
        ("iter_posts", "TrackingAnalyticsPostRow"),
        ("iter_sources", "TrackingAnalyticsSourceRow"),
    ):
        lines.append(f"    def {method}({page}) -> {iterator}[{row}]: ...")
    lines.append("")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    temporary = OUTPUT.with_name(f"services.tmp-{os.getpid()}.pyi")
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
            raise SystemExit("src/vedismm/services.pyi is stale; run scripts/sync_service_stubs.py")
        return
    temporary.replace(OUTPUT)


if __name__ == "__main__":
    main()
