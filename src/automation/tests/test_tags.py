from __future__ import annotations

import json
from pathlib import Path

from gitops_wp.tags import list_sha_tags

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "tags.json").read_text(encoding="utf-8"))


def test_lists_sha_tags_from_a_fixture_response() -> None:
    calls: list[tuple[str, dict[str, str] | None]] = []

    def fetch(url: str, headers: dict[str, str] | None) -> dict:
        calls.append((url, None if headers is None else dict(headers)))
        if url.startswith("https://ghcr.io/token"):
            return {"token": FIXTURE["token"]}
        return {"tags": FIXTURE["tags"]}

    tags = list_sha_tags("akramg478", "gitops-wordpress-platform", fetch=fetch)

    assert tags == ["sha-0123456789ab", "sha-abc123def456"]
    assert calls[0][0].startswith("https://ghcr.io/token?")
    assert "repository:akramg478/gitops-wordpress-platform:pull" in calls[0][0]
    assert calls[1][0] == "https://ghcr.io/v2/akramg478/gitops-wordpress-platform/tags/list"
    assert calls[1][1] == {"Authorization": "Bearer anonymous-token"}
