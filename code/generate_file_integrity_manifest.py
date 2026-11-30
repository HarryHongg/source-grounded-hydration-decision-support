#!/usr/bin/env python3
"""Create a stable inventory of files supplied in the reproducibility package."""

import csv
import hashlib
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PACKAGE_ROOT / "FILE_INTEGRITY_SHA256.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    files = sorted(
        path
        for path in PACKAGE_ROOT.rglob("*")
        if path.is_file()
        and path != OUTPUT
        and "__pycache__" not in path.parts
    )
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["relative_path", "size_bytes", "sha256"])
        for path in files:
            writer.writerow(
                [path.relative_to(PACKAGE_ROOT).as_posix(), path.stat().st_size, sha256(path)]
            )
    print(f"Wrote integrity records for {len(files)} files to {OUTPUT}.")


if __name__ == "__main__":
    main()
