from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from gitops_wp.backup import CommandError, RestoreRefused, dump_database, restore_database
from gitops_wp.tags import RegistryError, list_sha_tags


def _required_env(name: str) -> str:
    value = os.environ.get(name, "")
    if value == "":
        raise SystemExit(f"missing {name}")
    return value


def _port() -> int:
    raw = os.environ.get("MYSQL_PORT", "3306")
    try:
        port = int(raw)
    except ValueError as exc:
        raise SystemExit("MYSQL_PORT must be an integer") from exc
    return port


def _connection() -> dict[str, str | int]:
    return {
        "host": _required_env("MYSQL_HOST"),
        "user": _required_env("MYSQL_USER"),
        "password": _required_env("MYSQL_PASSWORD"),
        "database": _required_env("MYSQL_DATABASE"),
        "port": _port(),
    }


def _backup(args: argparse.Namespace) -> int:
    conn = _connection()
    if args.output is None or args.output == "-":
        dump_database(output=sys.stdout.buffer, **conn)  # type: ignore[arg-type]
        return 0
    target = Path(args.output)
    if target.is_dir():
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        target = target / f"wordpress-{stamp}.sql"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as handle:
        dump_database(output=handle, **conn)  # type: ignore[arg-type]
    print(target, file=sys.stderr)
    return 0


def _restore(args: argparse.Namespace) -> int:
    conn = _connection()
    with Path(args.input).open("rb") as handle:
        restore_database(source=handle, confirm=os.environ.get("CONFIRM_RESTORE", ""), **conn)  # type: ignore[arg-type]
    return 0


def _tags(args: argparse.Namespace) -> int:
    for tag in list_sha_tags(args.owner, args.image):
        print(tag)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gitops-wp")
    subcommands = parser.add_subparsers(dest="command", required=True)

    backup = subcommands.add_parser("backup", help="write a mysqldump to a file or stdout")
    backup.add_argument("--output", help="sql file, a directory, or - for stdout")
    backup.set_defaults(func=_backup)

    restore = subcommands.add_parser("restore", help="load a dump; requires CONFIRM_RESTORE=yes")
    restore.add_argument("--input", required=True, help="sql file to load")
    restore.set_defaults(func=_restore)

    tags = subcommands.add_parser("tags", help="list immutable sha tags in GHCR")
    tags.add_argument("--owner", default="akramg478")
    tags.add_argument("--image", default="gitops-wordpress-platform")
    tags.set_defaults(func=_tags)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (CommandError, RestoreRefused, RegistryError) as exc:
        print(exc, file=sys.stderr)
        return 1
