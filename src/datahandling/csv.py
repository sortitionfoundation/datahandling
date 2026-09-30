"""Reading ragged CSV files.

pandas' C parser decides the number of columns from the first line, and
raises if a later line is wider. We recover by reading the width out of the
error and retrying with explicit column numbers.
"""

import io
from collections.abc import Callable
from typing import Any, Final

import pandas as pd

from datahandling.errors import CsvFormatError, EmptyDataError

#: Give up after this many width corrections.
MAX_ATTEMPTS: Final[int] = 30


def decode(data: bytes) -> str:
    """Decode CSV bytes: UTF-8 (BOM stripped), else Windows-1252.

    Excel on Windows writes CSV as cp1252 unless asked otherwise, which is
    not valid UTF-8 as soon as a name contains an accent.
    """
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return data.decode("cp1252")
        except UnicodeDecodeError:
            # cp1252 leaves five bytes undefined; latin-1 never fails.
            return data.decode("latin-1")


def read_ragged_csv(
    make_stream: Callable[[], io.TextIOBase], **read_kws: Any
) -> pd.DataFrame:
    """Read a CSV whose lines may have different numbers of fields.

    `make_stream` must return a *fresh* stream each call, because a parse
    that fails part-way leaves its stream at a stale offset.
    """
    read_kws["skip_blank_lines"] = False
    read_width: int | None = None
    for _ in range(MAX_ATTEMPTS):
        if read_width is not None:
            read_kws["names"] = list(range(read_width))
        try:
            return pd.read_csv(make_stream(), **read_kws)
        except pd.errors.EmptyDataError as ex:
            raise EmptyDataError("The file contains no data.") from ex
        except pd.errors.ParserError as ex:
            try:
                read_width = int(str(ex).split()[-1])
            except ValueError:
                break
    raise CsvFormatError("Could not determine format of CSV file.")
