"""The single entry point: ``read(source, config)``."""

import io
from collections.abc import Iterable

import pandas as pd

from datahandling import csv as _csv
from datahandling import excel as _excel
from datahandling.errors import (
    DataHandlingError,
    EmptyDataError,
    InvalidConfigError,
    ReadError,
)
from datahandling.source import DataSource
from datahandling.types import FILE_TYPE_CONFIG, FileConfig, FileType


def read(
    source: DataSource,
    config: FileConfig | None = None,
    *,
    columns: Iterable[int] | None = None,
    rows: bool = False,
) -> pd.DataFrame:
    """Read `source` as configured, as an all-``object`` DataFrame.

    A pure function of its arguments: same bytes + config, same frame. The
    frame has no header row (``header=None``): the columns are labelled with
    their 0-based positions in the sheet and the rows are numbered from 1, so
    row labels equal spreadsheet row numbers.

    * ``rows=False`` (a preview): the whole sheet.
    * ``rows=True`` (an import): only rows ``config.first..config.last``
      (still renumbered from 1).
    * ``columns``: keep only these 0-based positions; the remaining columns
      keep their original labels.

    Missing cells are ``NaN``.
    """
    config = config or FileConfig()
    read_kws: dict = {"index_col": False, "header": None, "dtype": "object"}
    read_kws.update(
        {name: getattr(config, name) for name in _applicable(source)}
    )
    if rows:
        read_kws.update(_row_window(config))
    if columns is not None:
        usecols = sorted(set(columns))
        if any(
            isinstance(c, bool) or not isinstance(c, int) or c < 0
            for c in usecols
        ):
            raise InvalidConfigError(
                "Columns must be given as positions of 0 or more."
            )
        read_kws["usecols"] = usecols

    try:
        if source.file_type is FileType.XLS:
            read_kws.pop("sheet_name")
            df = _excel.read_sheet(source, config.sheet_name, **read_kws)
        else:
            text = _csv.decode(source.data)
            df = _csv.read_ragged_csv(
                lambda: io.StringIO(text),
                sep=read_kws.pop("sep"),
                quotechar=read_kws.pop("quotechar"),
                **read_kws,
            )
    except DataHandlingError:
        raise
    except (ValueError, pd.errors.ParserError) as ex:
        raise ReadError(
            f"{source.title!r} could not be read as configured ({ex})."
        ) from ex

    if not rows and columns is None and df.size == 0:
        raise EmptyDataError(f"{source.title!r} contains no data.")

    df.index += 1
    return df


def as_text(df: pd.DataFrame) -> pd.DataFrame:
    """Return `df` with every cell as ``str`` (``None`` where missing).

    `read()` keeps what the file holds (Excel gives ints, floats and
    datetimes); apps that store participant data as text convert with this.
    """
    cells = [
        [None if pd.isna(v) else str(v) for v in row]
        for row in df.itertuples(index=False, name=None)
    ]
    return pd.DataFrame(
        cells, index=df.index, columns=df.columns, dtype=object
    )


def _applicable(source: DataSource) -> tuple[str, ...]:
    return FILE_TYPE_CONFIG[source.file_type]


def _row_window(config: FileConfig) -> dict:
    """``first``/``last`` (1-based, inclusive) as skiprows/nrows."""
    first = config.first or 1
    window: dict = {"skiprows": first - 1}
    if config.last is not None:
        window["nrows"] = config.last - first + 1
    return window
