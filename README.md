# datahandling

Reads spreadsheet-like files (CSV, XLSX) **from bytes** into pandas
DataFrames. Stateless and filesystem-free, so it runs unchanged in Pyodide.

```python
from datahandling import DataSource, FileConfig, read, sheet_names

source = DataSource("people.xlsx", raw_bytes)
sheet_names(source)                                   # ["People", "Other"]
preview = read(source, FileConfig(sheet_name="People"))          # whole sheet
imported = read(source, FileConfig(first=2, last=50), rows=True,
                columns=[0, 2, 3])                               # an import
```

* `read(source, config)` is the single entry point: a pure function of the
  bytes and a frozen `FileConfig`. No header row; columns are labelled by
  0-based position, rows numbered from 1 (= spreadsheet row numbers); all
  columns are `object` dtype; missing cells are `NaN`. Excel keeps ints,
  floats and datetimes as they are — `as_text(df)` turns everything into
  `str`/`None` for apps that store text.
* Every user-caused problem is a `DataHandlingError` subclass with a
  displayable message (`UnknownFileTypeError`, `UnsupportedFormatError`,
  `InvalidConfigError`, `CsvFormatError`, `ExcelReadError`,
  `SheetNotFoundError`, `EmptyDataError`, `ReadError`).
* Ragged CSVs are recovered by reading the width out of pandas' parse error
  and retrying with a fresh stream (a deliberate workaround, kept).

## Changes from 0.1.0 (the `Path`-based `DataHandle`)

Rewritten, not ported; `tests/golden/old_behaviour.json` records what 0.1.0
did on the shared `tests/golden/cases.py` inputs and `test_parity_old.py`
checks the new reader against it. Deliberate differences:

| Change | Why |
|---|---|
| bytes in, no `Path`; stateless `read(source, config)`; frozen `FileConfig` | no filesystem in the browser; preview becomes cacheable |
| no `requires-python` cap | micropip enforces it; Pyodide runs 3.12+ |
| typed errors instead of bare `Exception` | callers can tell user errors from bugs |
| `sheet_names(source)` | a real sheet picker instead of `sheet_name: 0` |
| `FILE_QUOTE_OPTIONS` labels corrected | they were swapped |
| file type from the suffix is case-insensitive | `A.CSV` was rejected |
| legacy `.xls` gives a clear error | openpyxl cannot read it; the old app offered it anyway and failed obscurely |
| CSV decoding: UTF-8 (BOM stripped), else Windows-1252 | bytes need an encoding; Excel writes cp1252; a BOM used to end up in the first cell |
| `last` without `first` is honoured | the old import computed `nrows` only when both were set |
| empty file/sheet → `EmptyDataError` | used to be a pandas error / an empty frame |
| `column_naming`, `imported_data`, `import_data()`, `stats`, `title` setter | app state, not file reading — they move to the app's `FileDataSource` |

Kept on purpose: `excel_col_name`, per-type config filtering
(`FILE_TYPE_CONFIG`), the `index_col=False, header=None, dtype="object"`
read shape, the 1-based row numbering, `skip_blank_lines=False` (so blank
lines keep row numbers aligned with the sheet), and the dialog's
"auto-detect headings" semantics (`detect_column_names`: empty cells skipped,
duplicate headings only name the first column).

## Development

```bash
uv sync && uv run pytest && uv run ruff check .
# regenerate the old-behaviour golden (needs ../groupselect-app-ref synced):
cd ../groupselect-app-ref && uv run python ../datahandling/tests/golden/generate_old_behaviour.py
```

## Licence

MIT, see `LICENSE.md`.
