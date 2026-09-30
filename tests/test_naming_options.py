import pandas as pd
import pytest

from datahandling import (
    FILE_QUOTE_OPTIONS,
    FILE_SEP_OPTIONS,
    FILE_TYPE_CONFIG,
    FileType,
    column_specs,
    detect_column_names,
    excel_col_name,
)


@pytest.mark.parametrize(
    "n,expected",
    [(0, "A"), (1, "B"), (25, "Z"), (26, "AA"), (27, "AB"), (51, "AZ"),
     (52, "BA"), (701, "ZZ"), (702, "AAA"), (703, "AAB"), (18277, "ZZZ")],
)
def test_excel_col_name_matches_old_app(n, expected):
    assert excel_col_name(n) == expected


@pytest.mark.parametrize("bad", [-1, 1.5, "A", None, True])
def test_excel_col_name_rejects(bad):
    with pytest.raises(ValueError):
        excel_col_name(bad)


def test_column_specs():
    specs = column_specs([0, 2, 26], {2: "Age", 26: None})
    assert [(s.index, s.label, s.name, s.display_name) for s in specs] == [
        (0, "A", None, "A"),
        (2, "C", "Age", "Age"),
        (26, "AA", None, "AA"),
    ]


def sheet():
    df = pd.DataFrame(
        [["Name", "Age", "Age", None], ["Ann", "34", "x", "y"]],
        dtype="object",
    )
    df.index += 1
    return df


def test_detect_column_names_skips_empty_and_duplicate_headings():
    # Mirrors the old dialog: dropna, then drop_duplicates => the second
    # "Age" column is left out so it keeps whatever name it had.
    assert detect_column_names(sheet(), 1, [0, 1, 2, 3]) == {
        0: "Name",
        1: "Age",
    }
    assert detect_column_names(sheet(), 1, [1, 3]) == {1: "Age"}
    assert detect_column_names(sheet(), 2, [0, 2]) == {0: "Ann", 2: "x"}


def test_detect_column_names_out_of_range_rows_are_ignored():
    assert detect_column_names(sheet(), 0, [0]) == {}
    assert detect_column_names(sheet(), 3, [0]) == {}


def test_options_are_plain_data_and_labels_are_no_longer_swapped():
    assert list(FILE_SEP_OPTIONS) == [",", ";", "\t"]
    assert FILE_QUOTE_OPTIONS['"'] == 'Double quote (")'
    assert FILE_QUOTE_OPTIONS["'"] == "Single quote (')"
    assert isinstance(FILE_SEP_OPTIONS, dict)


def test_per_type_config_filtering_is_kept():
    assert FILE_TYPE_CONFIG[FileType.XLS] == ("decimal", "sheet_name")
    assert FILE_TYPE_CONFIG[FileType.CSV] == ("decimal", "sep", "quotechar")
