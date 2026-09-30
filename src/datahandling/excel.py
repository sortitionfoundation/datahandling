"""Reading Excel workbooks (``.xlsx``) via openpyxl."""

import zipfile
from typing import Any

import pandas as pd

from datahandling.errors import ExcelReadError, SheetNotFoundError
from datahandling.source import DataSource


def _open(source: DataSource) -> pd.ExcelFile:
    source.check_readable()
    try:
        return pd.ExcelFile(source.stream(), engine="openpyxl")
    except (zipfile.BadZipFile, KeyError, ValueError, OSError) as ex:
        raise ExcelReadError(
            f"{source.title!r} is not a readable Excel workbook ({ex})."
        ) from ex


def sheet_names(source: DataSource) -> list[str]:
    """Return the workbook's sheet names, in order."""
    with _open(source) as workbook:
        return [str(name) for name in workbook.sheet_names]


def read_sheet(
    source: DataSource, sheet_name: int | str, **read_kws: Any
) -> pd.DataFrame:
    """Read one sheet (by index or name) with the given pandas keywords."""
    with _open(source) as workbook:
        names = workbook.sheet_names
        if isinstance(sheet_name, int):
            if sheet_name >= len(names):
                raise SheetNotFoundError(
                    f"The workbook has no sheet number {sheet_name + 1} "
                    f"(it has {len(names)})."
                )
        elif sheet_name not in names:
            raise SheetNotFoundError(
                f"The workbook has no sheet named {sheet_name!r}."
            )
        return workbook.parse(sheet_name=sheet_name, **read_kws)
