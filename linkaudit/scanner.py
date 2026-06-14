"""Symlink auditing primitives."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional, Sequence

KINDS = ("broken", "outside", "absolute", "ok")


@dataclass(frozen=True)
class LinkRecord:
    """A single symlink and the label the scanner gave it."""

    path: str
    target: str
    kind: str
    resolved: Optional[str] = None

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "target": self.target,
            "kind": self.kind,
            "resolved": self.resolved,
        }


def normalize_root(root) -> Path:
    """Resolve *root* and fail loudly when it cannot be scanned."""
    path = Path(root)
    if not path.exists():
        raise FileNotFoundError("root does not exist: %s" % path)
    if not path.is_dir():
        raise NotADirectoryError("root is not a directory: %s" % path)
    return path.resolve()


def iter_links(root, max_depth: Optional[int] = None,
               skip: Sequence[str] = ()) -> Iterator[Path]:
    """Yield symlink paths below *root* without following directory links."""
    root = Path(root)
    ignored = set(skip)
    stack = [(root, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            with os.scandir(current) as entries:
                batch = sorted(entries, key=lambda entry: entry.name)
        except OSError:
            continue
        for entry in batch:
            if entry.name in ignored:
                continue
            child = Path(entry.path)
            if entry.is_symlink():
                yield child
                continue
            if entry.is_dir(follow_symlinks=False):
                if max_depth is not None and depth + 1 > max_depth:
                    continue
                stack.append((child, depth + 1))


def _display(link: Path, root: Path) -> str:
    try:
        return str(link.relative_to(root))
    except ValueError:
        return str(link)


def _escapes(resolved: Path, root: Path) -> bool:
    return root != resolved and root not in resolved.parents


def classify(link, root) -> LinkRecord:
    """Label one symlink as broken, outside, absolute or ok."""
    link = Path(link)
    root = Path(root)
    target = os.readlink(link)
    label = _display(link, root)
    try:
        resolved = link.resolve(strict=True)
    except OSError:
        return LinkRecord(label, target, "broken", None)
    text = str(resolved)
    if _escapes(resolved, root.resolve()):
        return LinkRecord(label, target, "outside", text)
    if os.path.isabs(target):
        return LinkRecord(label, target, "absolute", text)
    return LinkRecord(label, target, "ok", text)


def audit(root, max_depth=None, skip=(), kinds=None) -> dict:
    """Scan *root* and return a JSON-ready report document."""
    root_path = normalize_root(root)
    wanted = set(kinds) if kinds else set(KINDS)
    records = [
        record
        for record in (classify(link, root_path)
                       for link in iter_links(root_path, max_depth, skip))
        if record.kind in wanted
    ]
    records.sort(key=lambda record: record.path)
    counts = {kind: 0 for kind in KINDS}
    for record in records:
        counts[record.kind] += 1
    return {
        "schema_version": 1,
        "root": str(root_path),
        "counts": counts,
        "links": [record.as_dict() for record in records],
    }
