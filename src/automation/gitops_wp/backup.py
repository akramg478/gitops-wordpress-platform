from __future__ import annotations

import os
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO

Runner = Callable[..., subprocess.CompletedProcess[bytes]]


class CommandError(RuntimeError):
    pass


@contextmanager
def client_defaults(user: str, password: str, host: str, port: int) -> Iterator[str]:
    fd, name = tempfile.mkstemp(prefix="mysql-", suffix=".cnf")
    try:
        os.chmod(name, 0o600)
        payload = (
            "[client]\n"
            f"user={user}\n"
            f"password={password}\n"
            f"host={host}\n"
            f"port={port}\n"
        )
        os.write(fd, payload.encode())
        os.close(fd)
        fd = -1
        yield name
    finally:
        if fd >= 0:
            os.close(fd)
        Path(name).unlink(missing_ok=True)


def redact(text: str, password: str) -> str:
    if not password:
        return text
    return text.replace(password, "***")


def dump_database(
    *,
    host: str,
    user: str,
    password: str,
    database: str,
    output: IO[bytes],
    port: int = 3306,
    runner: Runner = subprocess.run,
) -> None:
    with client_defaults(user, password, host, port) as defaults_file:
        command = [
            "mysqldump",
            f"--defaults-extra-file={defaults_file}",
            "--single-transaction",
            "--quick",
            "--no-tablespaces",
            database,
        ]
        result = runner(command, stdout=output, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace") if result.stderr else ""
        raise CommandError(f"mysqldump exited {result.returncode}: {redact(detail, password)}")


def restore_database(
    *,
    host: str,
    user: str,
    password: str,
    database: str,
    source: IO[bytes],
    confirm: str,
    port: int = 3306,
    runner: Runner = subprocess.run,
) -> None:
    if confirm != "yes":
        raise RestoreRefused("set CONFIRM_RESTORE=yes to restore")
    with client_defaults(user, password, host, port) as defaults_file:
        command = [
            "mysql",
            f"--defaults-extra-file={defaults_file}",
            database,
        ]
        result = runner(
            command,
            stdin=source,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace") if result.stderr else ""
        raise CommandError(f"mysql exited {result.returncode}: {redact(detail, password)}")


class RestoreRefused(RuntimeError):
    pass
