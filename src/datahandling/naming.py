"""Column naming helpers."""

from collections.abc import Iterable
from typing import Any

from datahandling.types import ColumnSpec


def excel_col_name(n: int) -> str:
    """Return the spreadsheet letters of 0-based column `n` (0 -> "A")."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("Number must be a non-negative integer")
    letters = ""
    n += 1
    while n:
        n -= 1
        letters = chr(n % 26 + 65) + letters
        n //= 26
    return letters


def column_specs(
    indices: Iterable[int], naming: dict[int, str | None] | None = None
) -> list[ColumnSpec]:
    """Describe columns, attaching any chosen names from `naming`."""
    naming = naming or {}
    return [
        ColumnSpec(i, excel_col_name(i), naming.get(i)) for i in indices
    ]


def detect_column_names(
    df: Any, row: int, columns: Iterable[int]
) -> dict[int, str]:
    """Read column names from spreadsheet row `row` (1-based) of `df`.

    Mirrors the old import dialog: empty cells are skipped, and when several
    of the `columns` carry the same heading only the first keeps it (the
    others are left out, so the caller keeps whatever name they had).
    Out-of-range rows give an empty result.
    """
    if row < 1 or row > len(df):
        return {}
    cols = list(columns)
    found = (
        df.loc[row].iloc[cols].dropna().drop_duplicates().to_dict()
    )
    return {int(k): str(v) for k, v in found.items()}
