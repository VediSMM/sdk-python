from __future__ import annotations

import json
from typing import get_args, get_type_hints

import httpx

from vedismm import (
    AsyncVediSMM,
    PluginDraftRequest,
    PostConstraintRequest,
    PostCreateRequest,
    PostUpdateRequest,
    VediSMM,
    VkPhotoLayout,
)


def test_vk_photo_layout_is_optional_on_all_request_models() -> None:
    assert get_args(VkPhotoLayout) == ("carousel", "grid")
    for model in (PostConstraintRequest, PostCreateRequest, PostUpdateRequest, PluginDraftRequest):
        assert get_type_hints(model)["vk_story"] is bool
        assert get_type_hints(model)["vk_message_button"] is bool
        assert "vk_story" in model.__optional_keys__
        assert "vk_message_button" in model.__optional_keys__
        assert get_type_hints(model)["vk_photo_layout"] == VkPhotoLayout
        assert "vk_photo_layout" in model.__optional_keys__
    assert PluginDraftRequest.__required_keys__ == frozenset({"project_id"})


def test_vk_photo_layout_is_sent_at_top_level_and_omitted_on_unrelated_patch() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"data": {"id": 7, "options": {"vk_photo_layout": "grid"}}})

    photos: PostConstraintRequest = {
        "account_ids": [2],
        "media_ids": [31, 32],
        "vk_story": True,
        "vk_message_button": True,
        "vk_photo_layout": "grid",
    }
    draft: PostCreateRequest = {
        "title": "Album",
        "account_ids": [2],
        "media_ids": [31, 32],
        "vk_story": True,
        "vk_message_button": True,
        "vk_photo_layout": "grid",
    }
    patch: PostUpdateRequest = {
        "vk_photo_layout": "carousel",
        "vk_story": False,
        "vk_message_button": False,
    }
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        sdk = VediSMM(access_token="token", client=client)
        sdk.posts.check_post_constraints(json=photos)
        result = sdk.posts.create_post_draft(json=draft, idempotency_key="draft-1")
        sdk.posts.update_post_draft(path={"id": 7}, json={"title": "New"}, if_match='"1"')
        sdk.posts.update_post_draft(path={"id": 7}, json=patch, if_match='"2"')
    assert result.data["data"]["options"]["vk_photo_layout"] == "grid"
    assert [(r.method, r.url.path, json.loads(r.content)) for r in requests] == [
        ("POST", "/api/v1/posts/constraints", photos),
        ("POST", "/api/v1/posts", draft),
        ("PATCH", "/api/v1/posts/7", {"title": "New"}),
        (
            "PATCH",
            "/api/v1/posts/7",
            {"vk_photo_layout": "carousel", "vk_story": False, "vk_message_button": False},
        ),
    ]


async def test_plugin_preflight_reads_layout_from_the_saved_draft() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path.endswith("/preflight"):
            return httpx.Response(200, json={"data": {"vk_photo_layout": "grid"}})
        return httpx.Response(201, json={"data": {"id": 8, "options": {"vk_photo_layout": "grid"}}})

    plugin: PluginDraftRequest = {
        "project_id": "00000000-0000-4000-8000-000000000001",
        "account_ids": [2],
        "media_ids": [31, 32],
        "vk_story": True,
        "vk_message_button": True,
        "vk_photo_layout": "grid",
    }
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        sdk = AsyncVediSMM(access_token="token", client=client)
        await sdk.plugin_publications.create_plugin_publication_draft(
            json=plugin, idempotency_key="plugin-1"
        )
        preview = await sdk.plugin_publications.preflight_plugin_publication(
            path={"id": 8}, json={"action": "publish"}
        )
    assert preview.data["data"]["vk_photo_layout"] == "grid"
    assert [(r.url.path, json.loads(r.content)) for r in requests] == [
        ("/api/v1/plugin-publications/drafts", plugin),
        ("/api/v1/plugin-publications/8/preflight", {"action": "publish"}),
    ]
