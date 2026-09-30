"""The new reader reproduces the old library, case by case.

`golden/old_behaviour.json` was recorded by running the OLD Path-based
DataHandle (see generate_old_behaviour.py) on the shared `cases.py` inputs.
"""

import json
from pathlib import Path

import pandas as pd
import pytest
from cases import CASES

from datahandling import DataSource, FileConfig, read

GOLDEN = json.loads(
    (Path(__file__).parent / "golden" / "old_behaviour.json").read_text()
)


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


def test_every_case_is_recorded():
    assert set(GOLDEN["cases"]) == {c.name for c in CASES}


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_preview_matches_old(case):
    source = DataSource(case.filename, case.data)
    df = read(source, FileConfig(**case.config))
    assert frame(df) == GOLDEN["cases"][case.name]["preview"]


@pytest.mark.parametrize(
    "case", [c for c in CASES if c.import_args], ids=lambda c: c.name
)
def test_import_matches_old(case):
    source = DataSource(case.filename, case.data)
    df = read(
        source,
        FileConfig(**case.config),
        rows=True,
        columns=case.import_args["columns"],
    )
    assert frame(df) == GOLDEN["cases"][case.name]["import"]
