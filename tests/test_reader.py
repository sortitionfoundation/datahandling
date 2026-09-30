import io

import openpyxl
import pandas as pd
import pytest
from cases import XLSX

from datahandling import (
    CsvFormatError,
    DataSource,
    EmptyDataError,
    ExcelReadError,
    FileConfig,
    InvalidConfigError,
    ReadError,
    SheetNotFoundError,
    UnsupportedFormatError,
    as_text,
    read,
    sheet_names,
)
from datahandling import csv as dh_csv
from datahandling.source import _OLE2_MAGIC


def csv(text, name="a.csv", **cfg):
    return read(DataSource(name, text.encode()), FileConfig(**cfg))


# -- shape ------------------------------------------------------------------


def test_read_shape_header_none_object_dtype_one_based_index():
    df = csv("h;x\n1;2\n")
    assert list(df.index) == [1, 2]  # spreadsheet row numbers
    assert list(df.columns) == [0, 1]
    assert df.iloc[0, 0] == "h"  # the header row is data
    assert all(dt == object for dt in df.dtypes)


def test_numbers_stay_text_in_csv():
    assert csv("007;1,50\n").iloc[0].tolist() == ["007", "1,50"]


def test_blank_lines_keep_row_numbers_aligned_with_the_sheet():
    df = csv("a\n\nc\n")
    assert list(df.index) == [1, 2, 3]
    assert pd.isna(df.iloc[1, 0]) and df.iloc[2, 0] == "c"


def test_read_is_pure_and_config_is_untouched():
    src = DataSource("a.csv", b"a;b\n1;2\n")
    cfg = FileConfig(first=2)
    a, b = read(src, cfg), read(src, cfg)
    pd.testing.assert_frame_equal(a, b)
    assert cfg == FileConfig(first=2)
    a.iloc[0, 0] = "mutated"
    assert read(src, cfg).iloc[0, 0] == "a"  # no shared state


# -- rows / columns -----------------------------------------------------------


DATA = "r1;a\nr2;b\nr3;c\nr4;d\n"


def test_preview_ignores_first_and_last_rows_window_applies_them():
    assert len(csv(DATA, first=2, last=3)) == 4
    src = DataSource("a.csv", DATA.encode())
    df = read(src, FileConfig(first=2, last=3), rows=True)
    assert df.iloc[:, 0].tolist() == ["r2", "r3"]
    assert list(df.index) == [1, 2]  # renumbered, as the old app did


def test_rows_window_with_only_one_bound():
    src = DataSource("a.csv", DATA.encode())
    assert len(read(src, FileConfig(first=3), rows=True)) == 2
    # Old app silently ignored `last` without `first`; now honoured.
    assert len(read(src, FileConfig(last=2), rows=True)) == 2


def test_columns_keep_original_position_labels():
    src = DataSource("a.csv", b"a;b;c;d\n1;2;3;4\n")
    df = read(src, columns=[3, 1, 1])
    assert list(df.columns) == [1, 3]
    assert df.iloc[0].tolist() == ["b", "d"]


def test_bad_columns_are_config_errors_not_crashes():
    src = DataSource("a.csv", b"a;b\n1;2\n")
    with pytest.raises(InvalidConfigError):
        read(src, columns=[-1])
    with pytest.raises(ReadError, match="could not be read"):
        read(src, columns=[9])


# -- separators, quotes, encodings -----------------------------------------


def test_separator_quote_and_decimal_config():
    assert csv("a,b\n", sep=",").iloc[0].tolist() == ["a", "b"]
    assert csv("a\tb\n", sep="\t").iloc[0].tolist() == ["a", "b"]
    assert csv("'x;y';z\n", quotechar="'").iloc[0].tolist() == ["x;y", "z"]
    assert csv('"x;y";z\n').iloc[0].tolist() == ["x;y", "z"]


def test_utf8_bom_is_stripped():
    df = read(DataSource("a.csv", b"\xef\xbb\xbfName;x\n"))
    assert df.iloc[0, 0] == "Name"


def test_windows_1252_csv_falls_back():
    df = read(DataSource("a.csv", "Zoë;Zürich\n".encode("cp1252")))
    assert df.iloc[0].tolist() == ["Zoë", "Zürich"]


def test_undecodable_bytes_never_crash():
    assert dh_csv.decode(b"a\x81b") == "a\x81b"  # latin-1 last resort


# -- ragged CSV -------------------------------------------------------------


def test_ragged_width_is_recovered_from_the_parser_error():
    df = csv("a;b\n1;2;3;4\n5\n")
    assert df.shape == (3, 4)
    assert df.iloc[1].tolist()[:4] == ["1", "2", "3", "4"]


def test_retry_uses_a_fresh_stream_each_attempt():
    made = []

    def make():
        s = io.StringIO("a;b\n1;2;3\n4;5\n")
        made.append(s)
        return s

    df = dh_csv.read_ragged_csv(
        make, sep=";", header=None, index_col=False, dtype="object"
    )
    assert df.shape == (3, 3)
    assert len(made) == 2 and made[0] is not made[1]
    assert made[1].tell() > 0  # the retry really consumed its own stream


def test_gives_up_with_a_typed_error(monkeypatch):
    def always_fails(*a, **k):
        raise pd.errors.ParserError(
            "Error tokenizing data. C error: Expected 2 fields, saw 99999"
        )

    monkeypatch.setattr(pd, "read_csv", always_fails)
    calls = []
    monkeypatch.setattr(dh_csv.pd, "read_csv", lambda *a, **k: (
        calls.append(1), always_fails())[1])
    with pytest.raises(CsvFormatError, match="Could not determine format"):
        csv("a;b\n")
    assert len(calls) == dh_csv.MAX_ATTEMPTS


def test_unparseable_error_message_fails_fast(monkeypatch):
    calls = []

    def fails(*a, **k):
        calls.append(1)
        raise pd.errors.ParserError("no number at the end")

    monkeypatch.setattr(dh_csv.pd, "read_csv", fails)
    with pytest.raises(CsvFormatError):
        csv("a;b\n")
    assert calls == [1]


def test_empty_csv_is_a_typed_error():
    with pytest.raises(EmptyDataError):
        csv("")


# -- Excel ------------------------------------------------------------------


def xlsx(name="a.xlsx", **cfg):
    return read(DataSource(name, XLSX), FileConfig(**cfg))


def test_sheet_names():
    assert sheet_names(DataSource("a.xlsx", XLSX)) == [
        "People",
        "Other",
        "Offset",
    ]


def test_sheet_by_index_and_name_agree():
    pd.testing.assert_frame_equal(xlsx(sheet_name=1), xlsx(sheet_name="Other"))
    assert xlsx(sheet_name="Other").iloc[0].tolist() == ["p", "q"]


def test_sheet_not_found():
    with pytest.raises(SheetNotFoundError, match="sheet number 10"):
        xlsx(sheet_name=9)
    with pytest.raises(SheetNotFoundError, match="'Nope'"):
        xlsx(sheet_name="Nope")


def test_excel_values_are_not_stringified_but_as_text_does():
    df = xlsx()
    assert df.iloc[1, 1] == 34 and not isinstance(df.iloc[1, 1], str)
    t = as_text(df)
    assert t.iloc[1, 1] == "34" and t.iloc[2, 1] == "29.5"
    assert t.iloc[1, 3] is None and t.iloc[3].tolist() == [None] * 4
    assert t.iloc[4, 1] == "2020-01-02 03:04:00"


def test_bytesio_roundtrip_works_for_a_workbook_built_in_memory():
    wb = openpyxl.Workbook()
    wb.active.append(["a", "b"])
    buf = io.BytesIO()
    wb.save(buf)
    df = read(DataSource("x.xlsx", buf.getvalue()))
    assert df.iloc[0].tolist() == ["a", "b"]


def test_not_a_workbook_and_legacy_xls():
    with pytest.raises(ExcelReadError, match="not a readable Excel"):
        read(DataSource("a.xlsx", b"PK definitely not"))
    with pytest.raises(ExcelReadError):
        sheet_names(DataSource("a.xlsx", b"junk"))
    with pytest.raises(UnsupportedFormatError):
        read(DataSource("old.xls", _OLE2_MAGIC + b"x"))
    with pytest.raises(UnsupportedFormatError):
        sheet_names(DataSource("old.xls", _OLE2_MAGIC + b"x"))


def test_empty_sheet_is_a_typed_error():
    wb = openpyxl.Workbook()
    buf = io.BytesIO()
    wb.save(buf)
    with pytest.raises(EmptyDataError):
        read(DataSource("e.xlsx", buf.getvalue()))
