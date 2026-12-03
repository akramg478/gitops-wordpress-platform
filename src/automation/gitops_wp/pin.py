from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_TAG = re.compile(r"^sha-[0-9a-f]{12}$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_IMAGE_TAG = re.compile(
    r"(?m)^([ \t]*-[ \t]*name:[ \t]*ghcr\.io/akramg478/gitops-wordpress-platform(?:-tools)?[ \t]*\n"
    r"[ \t]*newTag:[ \t]*)(\S+)[ \t]*$"
)
_WP_DIGEST = re.compile(r"(?m)^([ \t]*gitops-wordpress-platform/image-digest:[ \t]*)(\S+)[ \t]*$")
_TOOLS_DIGEST = re.compile(
    r"(?m)^([ \t]*gitops-wordpress-platform/tools-image-digest:[ \t]*)(\S+)[ \t]*$"
)


def update_overlay(overlay: Path, tag: str, wordpress_digest: str, tools_digest: str) -> None:
    if _TAG.fullmatch(tag) is None:
        raise ValueError(f"tag must look like sha- plus 12 hex characters, got {tag}")
    if _DIGEST.fullmatch(wordpress_digest) is None:
        raise ValueError("wordpress digest must be sha256: and 64 hex characters")
    if _DIGEST.fullmatch(tools_digest) is None:
        raise ValueError("tools digest must be sha256: and 64 hex characters")

    kustomization = overlay / "kustomization.yaml"
    digest_patch = overlay / "digest-patch.yaml"
    original = kustomization.read_text(encoding="utf-8")
    updated, count = _IMAGE_TAG.subn(rf"\1{tag}", original)
    if count != 2:
        raise ValueError(f"expected to replace 2 image tags in {kustomization}, replaced {count}")
    kustomization.write_text(updated, encoding="utf-8")

    patch = digest_patch.read_text(encoding="utf-8")
    patch, wp_count = _WP_DIGEST.subn(rf"\1{wordpress_digest}", patch, count=1)
    patch, tools_count = _TOOLS_DIGEST.subn(rf"\1{tools_digest}", patch, count=1)
    if wp_count != 1 or tools_count != 1:
        raise ValueError(f"digest annotations missing in {digest_patch}")
    digest_patch.write_text(patch, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="pin an overlay to an immutable image tag")
    parser.add_argument("overlay")
    parser.add_argument("tag")
    parser.add_argument("wordpress_digest")
    parser.add_argument("tools_digest")
    args = parser.parse_args(argv)
    try:
        update_overlay(Path(args.overlay), args.tag, args.wordpress_digest, args.tools_digest)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
