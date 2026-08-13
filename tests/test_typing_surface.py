from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from typing import Optional, get_args, get_type_hints

from vedismm import (
    TrackingAnalyticsGeoResponse,
    TrackingLinkCreateRequest,
    TrackingSettings,
)
from vedismm.services import SERVICE_OPERATIONS
from vedismm.types import (
    PostTrackingRequestOptions,
    TrackingAnalyticsFilter,
    TrackingGeoFeatureCollection,
    TrackingGeoPoint,
    TrackingNetwork,
)


def test_type_stub_exposes_every_named_service_method() -> None:
    stub = Path("src/vedismm/services.pyi")
    tree = ast.parse(stub.read_text(encoding="utf-8"))
    methods_by_class = {
        node.name: {
            child.name
            for child in node.body
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }

    expected = {
        f"_{service.title().replace('_', '')}Service": set(methods)
        for service, methods in SERVICE_OPERATIONS.items()
    }
    expected.update(
        {
            f"_Async{service.title().replace('_', '')}Service": set(methods)
            for service, methods in SERVICE_OPERATIONS.items()
        }
    )
    expected["_TrackingLinksService"].add("iterate")
    expected["_AsyncTrackingLinksService"].add("iterate")
    for name in ("iter_links", "iter_posts", "iter_sources"):
        expected["_TrackingAnalyticsService"].add(name)
        expected["_AsyncTrackingAnalyticsService"].add(name)

    assert {name: methods_by_class[name] for name in expected} == expected

    class_by_name = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    sync_links = class_by_name["_TrackingLinksService"]
    sync_analytics = class_by_name["_TrackingAnalyticsService"]
    functions = {
        child.name: child for child in sync_links.body if isinstance(child, ast.FunctionDef)
    }
    analytics_functions = {
        child.name: child for child in sync_analytics.body if isinstance(child, ast.FunctionDef)
    }
    assert [argument.arg for argument in functions["create"].args.kwonlyargs] == [
        "idempotency_key",
        "headers",
        "timeout",
    ]
    assert functions["create"].args.kw_defaults[0] is None
    assert [argument.arg for argument in functions["disable"].args.kwonlyargs][:1] == ["if_match"]
    assert functions["disable"].args.kw_defaults[0] is None
    assert [argument.arg for argument in analytics_functions["geo"].args.kwonlyargs][:2] == [
        "from_date",
        "to_date",
    ]
    assert analytics_functions["geo"].args.kw_defaults[:2] == [None, None]


def test_tracking_models_preserve_strict_requests_open_responses_and_geojson() -> None:
    assert get_args(TrackingNetwork) == (
        "vk",
        "ok",
        "telegram",
        "instagram",
        "facebook",
        "x",
        "tumblr",
        "dzen",
        "pinterest",
        "linkedin",
        "mastodon",
        "bluesky",
        "discord",
        "threads",
        "reddit",
        "max",
        "youtube",
        "rutube",
        "tiktok",
    )
    assert get_type_hints(TrackingAnalyticsFilter)["network"] == Optional[str]
    assert get_args(get_type_hints(TrackingGeoFeatureCollection)["type"]) == ("FeatureCollection",)
    assert get_type_hints(TrackingGeoPoint)["coordinates"] == list[float]
    assert get_type_hints(PostTrackingRequestOptions)["tracking"] is TrackingSettings
    assert TrackingLinkCreateRequest.__required_keys__ == frozenset({"destination_url"})
    assert TrackingSettings.__required_keys__ == frozenset({"shorten_links", "add_source"})
    assert TrackingAnalyticsGeoResponse.__required_keys__ == frozenset({"data", "meta"})


def test_low_level_call_rejects_unknown_and_wrongly_typed_options(tmp_path: Path) -> None:
    fixture = tmp_path / "invalid_call_options.py"
    fixture.write_text(
        "from vedismm import VediSMMClient\n"
        "client = VediSMMClient()\n"
        'client.call("getMe", tiemout=1)\n'
        'client.call("getMe", timeout="wrong")\n',
        encoding="utf-8",
    )

    checked = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--strict",
            "--python-version",
            "3.9",
            "--no-error-summary",
            str(fixture),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert checked.returncode == 1
    assert checked.stdout.count('No overload variant of "call"') == 2
    assert "invalid_call_options.py:3:" in checked.stdout
    assert "invalid_call_options.py:4:" in checked.stdout
