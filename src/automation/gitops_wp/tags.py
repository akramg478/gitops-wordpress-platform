from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping

Fetch = Callable[[str, Mapping[str, str] | None], dict]


class RegistryError(RuntimeError):
    pass


def _is_sha_tag(tag: str) -> bool:
    if not tag.startswith("sha-") or len(tag) != 16:
        return False
    suffix = tag[4:]
    return all(char in "0123456789abcdef" for char in suffix)


def _http_json(url: str, headers: Mapping[str, str] | None) -> dict:
    request_headers = {"User-Agent": "gitops-wp", **dict(headers or {})}
    request = urllib.request.Request(url, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        raise RegistryError(f"registry request failed with HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RegistryError(f"registry request failed: {exc.reason}") from None
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RegistryError("registry returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise RegistryError("registry returned an unexpected payload")
    return payload


def list_sha_tags(owner: str, image: str, fetch: Fetch | None = None) -> list[str]:
    fetch_json = fetch or _http_json
    token_url = f"https://ghcr.io/token?service=ghcr.io&scope=repository:{owner}/{image}:pull"
    token_payload = fetch_json(token_url, None)
    token = token_payload.get("token")
    if not isinstance(token, str) or token == "":
        raise RegistryError("registry token response did not include a token")
    tags_url = f"https://ghcr.io/v2/{owner}/{image}/tags/list"
    tags_payload = fetch_json(tags_url, {"Authorization": f"Bearer {token}"})
    raw_tags = tags_payload.get("tags") or []
    if not isinstance(raw_tags, list):
        raise RegistryError("registry tag list had an unexpected shape")
    sha_tags = [tag for tag in raw_tags if isinstance(tag, str) and _is_sha_tag(tag)]
    return sorted(set(sha_tags))
