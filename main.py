"""Copy the pre-drawn entry image to the output directory.

The entry image is entry.png next to this file. The program writes it
to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png) byte for
byte, so two runs produce identical output. Standard library only,
no network access.
"""

import hashlib
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "entry.png"


def main() -> int:
    if not SRC.is_file() or SRC.stat().st_size == 0:
        print(f"missing entry image: {SRC}", file=sys.stderr)
        return 1
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.png"
    shutil.copyfile(SRC, dest)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    print(f"wrote {dest} ({dest.stat().st_size} bytes, sha256 {digest})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
