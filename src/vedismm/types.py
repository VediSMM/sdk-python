from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Generic, List, Mapping, Optional, TypeVar, Union

JSONPrimitive = Union[str, int, float, bool, None]
JSONValue = Union[JSONPrimitive, List["JSONValue"], Dict[str, "JSONValue"]]
T = TypeVar("T")


@dataclass(frozen=True)
class ApiResult(Generic[T]):
    data: T
    status_code: int
    headers: Mapping[str, str]
    request_id: Optional[str] = None
    etag: Optional[str] = None
