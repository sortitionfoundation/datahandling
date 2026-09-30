import dataclasses

import pytest

from datahandling import (
    ColumnSpec,
    DataSource,
    FileConfig,
    FileType,
    InvalidConfigError,
    UnknownFileTypeError,
    UnsupportedFormatError,
    detect_file_type,
)
from datahandling.source import _OLE2_MAGIC


def test_file_config_defaults_match_the_old_app():
    c = FileConfig()
    assert (c.first, c.last, c.decimal, c.sheet_name, c.sep, c.quotechar) == (
        None, None, ",", 0, ";", '"',
    )


def test_file_config_is_frozen_and_with_copies():
    c = FileConfig()
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.sep = ","
    d = c.with_(sep=",", first=2)
    assert (d.sep, d.first, c.sep, c.first) == (",", 2, ";", None)
    assert hash(c) == hash(FileConfig())  # usable as a cache key


@pytest.mark.parametrize(
    "kwargs",
    [
        {"first": 0},
        {"first": -1},
        {"first": True},
        {"first": 1.5},
        {"last": 0},
        {"first": 5, "last": 4},
        {"sheet_name": -1},
        {"sheet_name": 1.5},
        {"sheet_name": True},
        {"sep": ""},
        {"sep": ";;"},
        {"quotechar": ""},
        {"decimal": ",,"},
    ],
)
def test_invalid_configs_are_rejected(kwargs):
    with pytest.raises(InvalidConfigError):
        FileConfig(**kwargs)


def test_config_round_trips_through_dict():
    c = FileConfig(first=2, last=9, sheet_name="Data", sep="\t")
    assert FileConfig.from_dict(c.to_dict()) == c
    with pytest.raises(InvalidConfigError, match="Unknown"):
        FileConfig.from_dict({"sepp": ","})


@pytest.mark.parametrize(
    "name,expected",
    [
        ("a.xlsx", FileType.XLS),
        ("a.XLSX", FileType.XLS),
        ("a.xlsm", FileType.XLS),
        ("a.xls", FileType.XLS),
        ("a.csv", FileType.CSV),
        ("A.CSV", FileType.CSV),
        ("a.tsv", FileType.CSV),
        ("a.ssv", FileType.CSV),
        ("C:\\x\\y\\a.csv", FileType.CSV),
        ("dir/a.b.csv", FileType.CSV),
    ],
)
def test_detect_file_type(name, expected):
    assert detect_file_type(name) is expected


@pytest.mark.parametrize("name", ["a", "a.txt", "a.csv.bak", ".csv", "x.ods"])
def test_unknown_types(name):
    with pytest.raises(UnknownFileTypeError):
        detect_file_type(name)


def test_source_normalises_and_titles():
    s = DataSource("C:\\dir\\people.csv", bytearray(b"a;b\n"))
    assert s.data == b"a;b\n" and isinstance(s.data, bytes)
    assert s.file_type is FileType.CSV
    assert s.title == "people.csv"
    assert DataSource("x.dat", b"", file_type="csv").file_type is FileType.CSV
    assert s.stream().read() == b"a;b\n" and s.stream().tell() == 0


def test_legacy_xls_content_is_rejected_with_advice():
    s = DataSource("old.xls", _OLE2_MAGIC + b"rest")
    with pytest.raises(UnsupportedFormatError, match=r"\.xlsx"):
        s.check_readable()


def test_column_spec_display_name():
    assert ColumnSpec(2, "C").display_name == "C"
    assert ColumnSpec(2, "C", "Age").display_name == "Age"
    assert ColumnSpec(2, "C", "").display_name == "C"
