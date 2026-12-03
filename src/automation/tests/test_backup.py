from __future__ import annotations

import io
import subprocess

import pytest

from gitops_wp.backup import CommandError, dump_database


def test_dump_does_not_put_the_password_on_the_command_line() -> None:
    seen: list[list[str]] = []

    def runner(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        seen.append(command)
        output = _kwargs["stdout"]
        assert isinstance(output, io.BytesIO)
        output.write(b"-- dump\n")
        return subprocess.CompletedProcess(command, 0, b"", b"")

    buffer = io.BytesIO()
    dump_database(
        host="db.internal",
        user="wordpress",
        password="s3cret-value",
        database="wordpress",
        output=buffer,
        runner=runner,
    )

    assert buffer.getvalue() == b"-- dump\n"
    assert seen
    assert all("s3cret-value" not in part for part in seen[0])
    assert seen[0][0] == "mysqldump"
    assert "--single-transaction" in seen[0]


def test_dump_failure_redacts_the_password() -> None:
    def runner(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(command, 2, b"", b"access denied for s3cret-value")

    with pytest.raises(CommandError, match="exited 2") as caught:
        dump_database(
            host="db.internal",
            user="wordpress",
            password="s3cret-value",
            database="wordpress",
            output=io.BytesIO(),
            runner=runner,
        )

    assert "s3cret-value" not in str(caught.value)
    assert "***" in str(caught.value)
