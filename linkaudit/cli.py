"""Command line entry point for linkaudit."""

from __future__ import annotations

import argparse
import json
import sys

from . import scanner

FAIL_MODES = ("never", "broken", "any")
FAILING_KINDS = ("broken", "outside", "absolute")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linkaudit",
        description="Report broken, absolute and escaping symlinks under a root.",
    )
    parser.add_argument("root", help="directory to scan")
    parser.add_argument("--json", action="store_true",
                        help="emit a JSON report instead of text")
    parser.add_argument("--max-depth", type=int, default=None, metavar="N",
                        help="stop descending after N levels")
    parser.add_argument("--skip", action="append", default=[], metavar="NAME",
                        help="directory name to ignore, repeatable")
    parser.add_argument("--kind", action="append", choices=scanner.KINDS,
                        help="only report this kind, repeatable")
    parser.add_argument("--fail-on", choices=FAIL_MODES, default="never",
                        help="exit 1 when findings match (default: never)")
    return parser


def should_fail(document: dict, mode: str) -> bool:
    counts = document["counts"]
    if mode == "never":
        return False
    if mode == "broken":
        return counts["broken"] > 0
    return any(counts[kind] > 0 for kind in FAILING_KINDS)


def render_text(document: dict) -> str:
    lines = []
    for record in document["links"]:
        if record["kind"] == "ok":
            continue
        lines.append("{kind:<8} {path} -> {target}".format(**record))
    counts = document["counts"]
    summary = ", ".join("%s=%d" % (kind, counts[kind]) for kind in scanner.KINDS)
    lines.append("scanned %s: %s" % (document["root"], summary))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_depth is not None and args.max_depth < 0:
        parser.error("--max-depth must be zero or greater")
    try:
        document = scanner.audit(
            args.root, max_depth=args.max_depth, skip=args.skip, kinds=args.kind
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        print("linkaudit: %s" % exc, file=sys.stderr)
        return 2
    if args.json:
        json.dump(document, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(render_text(document))
    return 1 if should_fail(document, args.fail_on) else 0


if __name__ == "__main__":
    raise SystemExit(main())
