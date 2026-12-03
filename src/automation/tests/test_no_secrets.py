from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DEPLOY = ROOT / "deploy"

FORBIDDEN = (
    re.compile(r"(?i)(^|\s)password\s*:"),
    re.compile(r"MYSQL_ROOT_PASSWORD\s*:"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----"),
)


def _rendered_files() -> list[Path]:
    files: list[Path] = []
    for path in DEPLOY.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix not in {".yaml", ".yml"}:
            continue
        if path.name == "secret.example.yaml":
            continue
        files.append(path)
    return files


def test_manifests_do_not_contain_secret_material() -> None:
    failures: list[str] = []
    for path in _rendered_files():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for pattern in FORBIDDEN:
                if pattern.search(line):
                    failures.append(f"{path.relative_to(ROOT)}:{number}: {line.strip()}")
    assert failures == []


def test_example_secret_is_not_part_of_a_kustomization() -> None:
    for path in DEPLOY.rglob("kustomization.yaml"):
        text = path.read_text(encoding="utf-8")
        assert "secret.example.yaml" not in text


def test_kustomize_build_has_no_secret_lines() -> None:
    kustomize = shutil.which("kustomize")
    if kustomize is None:
        pytest.skip("kustomize is not installed")
    for overlay in ("staging", "production"):
        rendered = subprocess.run(
            [kustomize, "build", str(DEPLOY / "apps" / "overlays" / overlay)],
            check=True,
            capture_output=True,
            text=True,
        )
        for number, line in enumerate(rendered.stdout.splitlines(), start=1):
            for pattern in FORBIDDEN:
                if pattern.search(line):
                    pytest.fail(f"{overlay} rendered line {number}: {line.strip()}")
