"""Input files + configs shared by the old-behaviour golden and the tests.

Pure data: each case is a `Case(name, filename, data, config, import_args)`.
`config` uses the OLD dict keys (``first``, ``last``, ``decimal``,
``sheet_name``, ``sep``, ``quotechar``); ``import_args`` (optional) is
``{"columns": [...]}`` and makes the import path run as well, with
``first``/``last`` from `config`.
"""

import datetime
import io
from dataclasses import dataclass, field
from typing import Any

import openpyxl


@dataclass(frozen=True)
class Case:
    name: str
    filename: str
    data: bytes
    config: dict[str, Any] = field(default_factory=dict)
    import_args: dict[str, Any] | None = None


def _xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "People"
    ws.append(["Name", "Age", "City", "Note"])
    ws.append(["Ann", 34, "Oslo", None])
    ws.append(["Bo", 29.5, None, "x"])
    ws.append([None, None, None, None])
    ws.append(["Cy", datetime.datetime(2020, 1, 2, 3, 4), "Rome", "y"])
    ws2 = wb.create_sheet("Other")
    ws2.append(["p", "q"])
    ws2.append(["r", "s"])
    ws3 = wb.create_sheet("Offset")
    ws3["C3"] = "corner"
    ws3["D4"] = 7
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


XLSX = _xlsx()

CASES: list[Case] = [
    Case("csv_semicolon_default", "a.csv", b"n;a;c\nAnn;34;Oslo\nBo;29;Rome\n"),
    Case("csv_comma", "a.csv", b"n,a,c\nAnn,34,Oslo\nBo,29,Rome\n", {"sep": ","}),
    Case("csv_tab", "a.tsv", b"n\ta\tc\nAnn\t34\tOslo\n", {"sep": "\t"}),
    Case(
        "csv_quoted_separator_inside",
        "a.csv",
        b'n;a\n"Doe; Jane";5\n"Say ""hi""";6\n',
    ),
    Case(
        "csv_single_quote_char",
        "a.csv",
        b"n;a\n'Doe; Jane';5\n",
        {"quotechar": "'"},
    ),
    Case(
        "csv_ragged_wider_later",
        "a.csv",
        b"a;b\n1;2\n3;4;5;6\n7\n",
    ),
    Case("csv_ragged_narrower", "a.csv", b"a;b;c;d\n1;2\n3\n4;5;6;7\n"),
    Case(
        "csv_blank_lines_and_empty_cells",
        "a.csv",
        b"a;b;c\n1;;3\n\n;;\n4;5;6\n",
    ),
    Case("csv_no_trailing_newline", "a.csv", b"a;b\n1;2"),
    Case("csv_utf8", "a.csv", "name;city\nZoë;Zürich\n参加者;東京\n".encode()),
    Case(
        "csv_import_rows_and_columns",
        "a.csv",
        b"h1;h2;h3;h4\n1;2;3;4\n5;6;7;8\n9;10;11;12\n13;14;15;16\n",
        {"first": 3, "last": 4},
        {"columns": [0, 2]},
    ),
    Case(
        "csv_import_first_only",
        "a.csv",
        b"h1;h2\n1;2\n3;4\n5;6\n",
        {"first": 2},
        {"columns": [0, 1]},
    ),
    Case(
        "csv_import_ragged_with_columns",
        "a.csv",
        b"a;b\n1;2;3;4\n5;6\n",
        {"first": 2},
        {"columns": [0, 3]},
    ),
    Case("xlsx_first_sheet", "a.xlsx", XLSX),
    Case("xlsx_sheet_by_index", "a.xlsx", XLSX, {"sheet_name": 1}),
    Case("xlsx_leading_empty_cells", "a.xlsx", XLSX, {"sheet_name": 2}),
    Case(
        "xlsx_import_rows_and_columns",
        "a.xlsx",
        XLSX,
        {"first": 2, "last": 3},
        {"columns": [0, 1, 3]},
    ),
]
