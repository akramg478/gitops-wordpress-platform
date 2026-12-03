from __future__ import annotations

import io
import subprocess

import pytest

from gitops_wp.backup import CommandError, RestoreRefused, restore_database


def test_restore_refuses_without_confirmation() -> None:
    def runner(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        raise AssertionError(command)

    with pytest.raises(RestoreRefused):
        restore_database(
            host="db.internal",
            user="wordpress",
            password="s3cret-value",
            database="wordpress",
            source=io.BytesIO(b"SELECT 1;\n"),
            confirm="no",
            runner=runner,
        )


def test_restore_loads_the_dump_without_the_password_on_argv() -> None:
    seen: list[list[str]] = []

    def runner(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        seen.append(command)
        source = _kwargs["stdin"]
        assert isinstance(source, io.BytesIO)
        assert source.read() == b"SELECT 1;\n"
        return subprocess.CompletedProcess(command, 0, b"", b"")

    restore_database(
        host="db.internal",
        user="wordpress",
        password="s3cret-value",
        database="wordpress",
        source=io.BytesIO(b"SELECT 1;\n"),
        confirm="yes",
        runner=runner,
    )

    assert seen[0][0] == "mysql"
    assert seen[0][-1] == "wordpress"
    assert all("s3cret-value" not in part for part in seen[0])


def test_restore_failure_redacts_the_password() -> None:
    def runner(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(command, 1, b"", b"bad password s3cret-value")

    with pytest.raises(CommandError) as caught:
        restore_database(
            host="db.internal",
            user="wordpress",
            password="s3cret-value",
            database="wordpress",
            source=io.BytesIO(b"SELECT 1;\n"),
            confirm="yes",
            runner=runner,
        )

    assert "s3cret-value" not in str(caught.value)
