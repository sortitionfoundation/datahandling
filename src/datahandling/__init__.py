"""Reading spreadsheet-like files from bytes into pandas DataFrames.

::

    source = DataSource("people.xlsx", raw_bytes)
    names = sheet_names(source)                  # Excel only
    df = read(source, FileConfig(sheet_name=0))  # preview: the whole sheet
    df = read(source, config, rows=True, columns=[0, 2, 3])  # an import

Stateless: every function is a pure function of the bytes and an immutable
`FileConfig`. No filesystem access anywhere.
"""

from datahandling.errors import (
    CsvFormatError,
    DataHandlingError,
    EmptyDataError,
    ExcelReadError,
    InvalidConfigError,
    ReadError,
    SheetNotFoundError,
    UnknownFileTypeError,
    UnsupportedFormatError,
)
from datahandling.excel import sheet_names
from datahandling.naming import (
    column_specs,
    detect_column_names,
    excel_col_name,
)
from datahandling.options import FILE_QUOTE_OPTIONS, FILE_SEP_OPTIONS
from datahandling.reader import as_text, read
from datahandling.source import DataSource, detect_file_type
from datahandling.types import (
    FILE_TYPE_CONFIG,
    ColumnSpec,
    FileConfig,
    FileType,
)

__all__ = [
    "FILE_QUOTE_OPTIONS",
    "FILE_SEP_OPTIONS",
    "FILE_TYPE_CONFIG",
    "ColumnSpec",
    "CsvFormatError",
    "DataHandlingError",
    "DataSource",
    "EmptyDataError",
    "ExcelReadError",
    "FileConfig",
    "FileType",
    "InvalidConfigError",
    "ReadError",
    "SheetNotFoundError",
    "UnknownFileTypeError",
    "UnsupportedFormatError",
    "as_text",
    "column_specs",
    "detect_column_names",
    "detect_file_type",
    "excel_col_name",
    "read",
    "sheet_names",
]
