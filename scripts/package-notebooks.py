#!/usr/bin/env python3
"""Publish the same catalogued notebooks for the CLI and desktop lab bundles."""

import argparse
import json
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def package(output):
    source = Path(__file__).resolve().parents[1] / "runtime/notebooks"
    catalog = source / "catalog.json"
    items = json.loads(catalog.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(catalog, output / catalog.name)
    with ZipFile(output / "heteroes-notebooks.zip", "w") as archive:
        for entry in items:
            name = entry["file"]
            if Path(name).name != name or not name.endswith(".ipynb") or name in archive.namelist():
                raise ValueError(f"Invalid or duplicate notebook name {name!r}")
            data = (source / name).read_bytes()
            (output / name).write_bytes(data)
            # Fixed timestamps keep the ZIP reproducible across different checkouts.
            info = ZipInfo(name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
