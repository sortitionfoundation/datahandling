"""Record what the OLD datahandling (v0.1.0, `Path`-based) does.

Run in the reference environment (it has the old library installed):

    cd /workspace/groupselect-app-ref
    PYTHONDONTWRITEBYTECODE=1 uv run python \
        /workspace/datahandling/tests/golden/generate_old_behaviour.py

Writes `old_behaviour.json` next to this script. New-library tests replay the
same cases (`cases.py`) and compare, except for the documented differences.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import datahandling  # noqa: E402  (the OLD one, from site-packages)
from cases import CASES  # noqa: E402

assert hasattr(datahandling, "DataHandle"), "expected the OLD datahandling"
REF = Path("/workspace/datahandling-ref")


def kind(v):
    if isinstance(v, str):
        return "str"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if hasattr(v, "year"):
        return "datetime"
    return type(v).__name__


def frame(df):
    return {
        "index": [int(i) for i in df.index],
        "columns": [int(c) for c in df.columns],
        "cells": [
            [None if pd.isna(v) else [kind(v), str(v)] for v in row]
            for row in df.itertuples(index=False, name=None)
        ],
    }


def old_import_config(cfg, columns):
    """Copy of `DataImportHandle.import_data`'s file_config computation."""
    first, last = cfg.get("first"), cfg.get("last")
    return {
        "skiprows": first - 1 if first is not None else 0,
        "nrows": (
            (last - first + 1)
            if not (first is None or last is None)
            else None
        ),
        "usecols": sorted(columns),
        "dtype": "str",
    }


def main():
    head = subprocess.run(
        ["git", "-C", str(REF), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    out = {
        "reference": {
            "datahandling_commit": head,
            "pandas": pd.__version__,
            "note": "old Path-based DataHandle, run in groupselect-app-ref",
        },
        "cases": {},
    }
    with tempfile.TemporaryDirectory() as tmp:
        for case in CASES:
            path = Path(tmp) / case.filename
            path.write_bytes(case.data)
            ftype = (
                datahandling.FILE_TYPE_XLS
                if case.filename.endswith(".xlsx")
                else datahandling.FILE_TYPE_CSV
            )
            handle = datahandling.DataHandle(path, ftype)
            handle.update_file_config(**case.config)
            entry = {"preview": frame(handle.preview())}
            if case.import_args:
                cols = case.import_args["columns"]
                df = handle.read(
                    file_config=old_import_config(case.config, cols)
                )
                entry["import"] = frame(df)
            out["cases"][case.name] = entry
    (HERE / "old_behaviour.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(out['cases'])} cases (old commit {head[:7]})")


if __name__ == "__main__":
    main()
