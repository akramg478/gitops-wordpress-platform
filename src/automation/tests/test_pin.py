from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from gitops_wp.pin import update_overlay

ROOT = Path(__file__).resolve().parents[3]
WP_DIGEST = "sha256:" + ("ab" * 32)
TOOLS_DIGEST = "sha256:" + ("cd" * 32)


def test_live_overlays_start_at_the_bootstrap_tag() -> None:
    for name in ("staging", "production"):
        overlay = ROOT / "deploy" / "apps" / "overlays" / name
        kustomization = (overlay / "kustomization.yaml").read_text(encoding="utf-8")
        digest = (overlay / "digest-patch.yaml").read_text(encoding="utf-8")
        assert kustomization.count("newTag: sha-bootstrap") == 2
        assert "gitops-wordpress-platform/image-digest: unset" in digest
        assert "gitops-wordpress-platform/tools-image-digest: unset" in digest


def test_update_overlay_rewrites_tags_and_digests(tmp_path: Path) -> None:
    source = ROOT / "deploy" / "apps" / "overlays" / "staging"
    overlay = tmp_path / "staging"
    shutil.copytree(source, overlay)

    update_overlay(overlay, "sha-abc123def456", WP_DIGEST, TOOLS_DIGEST)

    kustomization = (overlay / "kustomization.yaml").read_text(encoding="utf-8")
    digest = (overlay / "digest-patch.yaml").read_text(encoding="utf-8")
    assert "newTag: sha-bootstrap" not in kustomization
    assert kustomization.count("newTag: sha-abc123def456") == 2
    assert f"gitops-wordpress-platform/image-digest: {WP_DIGEST}" in digest
    assert f"gitops-wordpress-platform/tools-image-digest: {TOOLS_DIGEST}" in digest


def test_update_overlay_rejects_a_moving_tag(tmp_path: Path) -> None:
    source = ROOT / "deploy" / "apps" / "overlays" / "staging"
    overlay = tmp_path / "staging"
    shutil.copytree(source, overlay)

    with pytest.raises(ValueError, match="sha-"):
        update_overlay(overlay, "main", WP_DIGEST, TOOLS_DIGEST)
