from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar, Union

JSONPrimitive = Union[str, int, float, bool, None]
JSONValue = Union[JSONPrimitive, list["JSONValue"], dict[str, "JSONValue"]]
T = TypeVar("T")


@dataclass(frozen=True)
class ApiResult(Generic[T]):
    data: T
    status_code: int
    headers: Mapping[str, str]
    request_id: str | None = None
    etag: str | None = None
