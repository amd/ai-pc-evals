# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The ``kv`` command. ``main(argv)`` runs one command and returns the exit status."""
import argparse
import sys

from kvstore import registry
from kvstore.errors import TransferError
from kvstore.transfer import export_store, import_store

#: Backends that keep their data in the file named by --path.
FILE_BACKENDS = ("jsonl",)


def build_parser():
    parser = argparse.ArgumentParser(prog="kv", description="A small key-value store.")
    parser.add_argument("--backend", default="memory", choices=registry.available(),
                        help="where the data is kept (default: memory)")
    parser.add_argument("--path", metavar="FILE", help="the file of a backend that keeps its data in one")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    one = commands.add_parser("set", help="store VALUE under KEY")
    one.add_argument("key")
    one.add_argument("value")
    one = commands.add_parser("get", help="print the value of KEY")
    one.add_argument("key")
    one = commands.add_parser("delete", help="remove KEY")
    one.add_argument("key")
    commands.add_parser("list", help="print every key, one per line")
    one = commands.add_parser("export", help="write everything to FILE")
    one.add_argument("file")
    one = commands.add_parser("import", help="read everything from FILE, an export")
    one.add_argument("file")
    commands.add_parser("backends", help="print the names of the backends, one per line")
    return parser


def main(argv=None, out=None, err=None):
    """Run one command. Returns 0, or 1 when the command failed (a missing key, an unreadable export).

    A command line that cannot be understood ends the usual argparse way: a message and exit status 2.
    """
    out = out or sys.stdout
    err = err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "backends":
        for name in registry.available():
            print(name, file=out)
        return 0
    options = {}
    if args.backend in FILE_BACKENDS:
        if not args.path:
            parser.error(f"--backend {args.backend} needs --path FILE")
        options["path"] = args.path
    backend = registry.create(args.backend, **options)
    try:
        return _run(args, backend, out, err)
    finally:
        backend.close()


def _run(args, backend, out, err):
    try:
        if args.command == "set":
            backend.set(args.key, args.value)
        elif args.command == "get":
            print(backend.get(args.key), file=out)
        elif args.command == "delete":
            backend.delete(args.key)
        elif args.command == "list":
            for key in backend.keys():
                print(key, file=out)
        elif args.command == "export":
            print(f"exported {export_store(backend, args.file)} keys", file=out)
        elif args.command == "import":
            print(f"imported {import_store(backend, args.file)} keys", file=out)
    except KeyError:
        print(f"no such key: {args.key}", file=err)
        return 1
    except TransferError as exc:
        print(f"error: {exc}", file=err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
