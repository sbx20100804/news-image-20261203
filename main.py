#!/usr/bin/env python3
"""Ship the finished front page as this competition entry.

The drawing step (draw_news.py) produces ``entry.png`` beside this file.
This script copies that file into the output directory named by the
``MAKEFUN_OUTPUT_DIR`` environment variable (``/output`` when unset),
checks the copy byte for byte, and prints its SHA-256 digest so the
result can be compared across runs.

Standard library only: no third-party packages are involved.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

ENTRY_NAME = "entry.png"
DEFAULT_OUTPUT_DIR = "/output"


def locate_entry() -> Path:
    """Return the path of the entry image sitting next to this script."""
    here = Path(__file__).resolve().parent
    candidate = here / ENTRY_NAME
    if not candidate.is_file():
        raise SystemExit(f"entry image missing: {candidate} (run draw_news.py first)")
    return candidate


def resolve_output_dir() -> Path:
    """Read the output directory from the environment, falling back to /output."""
    raw = os.environ.get("MAKEFUN_OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    return Path(raw).expanduser()


def digest_file(path: Path) -> str:
    """SHA-256 hex digest of a file, streamed in chunks."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def publish_entry() -> Path:
    """Copy entry.png into the output directory and verify the copy."""
    source = locate_entry()
    destination_dir = resolve_output_dir()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / ENTRY_NAME

    shutil.copyfile(source, destination)

    source_digest = digest_file(source)
    copied_digest = digest_file(destination)
    if source_digest != copied_digest:
        destination.unlink(missing_ok=True)
        raise SystemExit(
            f"copy check failed: {source} ({source_digest}) "
            f"!= {destination} ({copied_digest})"
        )
    if destination.stat().st_size != source.stat().st_size:
        raise SystemExit("copy check failed: file sizes differ after copy")
    print(f"copied {source} -> {destination}")
    print(f"sha256: {copied_digest}")
    return destination


def main() -> int:
    """Entry point: publish the image, return 0 on success."""
    publish_entry()
    return 0


if __name__ == "__main__":
    sys.exit(main())
