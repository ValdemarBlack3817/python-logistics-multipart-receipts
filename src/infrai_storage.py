"""Small typed REST client for the storage calls used by this example."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, error: dict[str, Any], status: int) -> None:
        self.error = error
        self.status = status
        super().__init__(str(error))


@dataclass(frozen=True)
class StorageClient:
    api_key: str
    base_url: str = "https://api.infrai.cc"

    @classmethod
    def from_environment(cls) -> "StorageClient":
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("Set INFRAI_API_KEY before running the example")
        return cls(key)

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        encoded = None if body is None else json.dumps(body).encode("utf-8")
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=encoded,
                method=method,
                headers={
                    "Authorization": "Bearer " + self.api_key,
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    payload = json.loads(response.read().decode("utf-8"))
                    return self._envelope(payload, status)
            except HTTPError as response:
                payload = json.loads(response.read().decode("utf-8"))
                if response.code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                return self._envelope(payload, response.code)
            except URLError as exc:
                raise RuntimeError("Storage request could not be sent") from exc
        raise RuntimeError("Storage request retry limit reached")

    @staticmethod
    def _envelope(payload: dict[str, Any], status: int) -> Any:
        if not payload.get("ok"):
            raise InfraiError(payload.get("error") or {"message": "request rejected"}, status)
        return payload.get("data")

    def create_bucket(self, name: str) -> Any:
        return self._call("POST", "/v1/storage/bucket/create", {"name": name})

    def create_multipart(self, bucket: str, key: str, content_type: str) -> Any:
        # Canonical capability: storage.multipart.create
        return self._call(
            "POST", f"/v1/storage/multipart/create/{bucket}",
            {"key": key, "content_type": content_type, "idempotency_key": key},
        )

    def presign_part(self, upload_id: str, part_number: int) -> Any:
        return self._call(
            "POST", f"/v1/storage/multipart/presign_part/{upload_id}/{part_number}",
            {"upload_id": upload_id, "part_number": part_number, "idempotency_key": f"{upload_id}:{part_number}"},
        )

    def complete_multipart(self, upload_id: str, parts: list[dict[str, Any]]) -> Any:
        return self._call(
            "POST", f"/v1/storage/multipart/complete/{upload_id}",
            {"parts": parts, "idempotency_key": upload_id},
        )
