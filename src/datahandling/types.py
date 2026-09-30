"""Plain, immutable types: file type, file config, column description."""

from dataclasses import asdict, dataclass, replace
from enum import Enum
from typing import Any, Self

from datahandling.errors import InvalidConfigError


class FileType(str, Enum):
    """The kinds of file that can be read."""

    XLS = "xls"  # Excel workbooks (.xlsx/.xlsm; legacy .xls is rejected)
    CSV = "csv"  # delimiter-separated text (.csv/.tsv/.ssv)


@dataclass(frozen=True)
class FileConfig:
    """How to read a file. Immutable: change it with `with_()`.

    `first` / `last` are 1-based *spreadsheet row numbers* of the first and
    last data row (inclusive); ``None`` means the start / end of the sheet.
    They only take effect when reading with ``rows=True`` (an import); a
    preview always shows the whole sheet so row numbers stay meaningful.
    `sheet_name` (Excel only) is a sheet index or name. `sep` and
    `quotechar` (CSV only) are single characters.
    """

    first: int | None = None
    last: int | None = None
    decimal: str = ","
    sheet_name: int | str = 0
    sep: str = ";"
    quotechar: str = '"'

    def __post_init__(self) -> None:
        """Reject values that can never be valid."""
        for name in ("first", "last"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 1
            ):
                raise InvalidConfigError(
                    f"'{name}' must be a row number of 1 or more."
                )
        if (
            self.first is not None
            and self.last is not None
            and self.last < self.first
        ):
            raise InvalidConfigError(
                "The last row must not be before the first row."
            )
        if isinstance(self.sheet_name, bool) or not isinstance(
            self.sheet_name, (int, str)
        ):
            raise InvalidConfigError("'sheet_name' must be an index or name.")
        if isinstance(self.sheet_name, int) and self.sheet_name < 0:
            raise InvalidConfigError("A sheet index must be 0 or more.")
        for name in ("sep", "quotechar", "decimal"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) != 1:
                raise InvalidConfigError(
                    f"'{name}' must be a single character."
                )

    def with_(self, **changes: Any) -> Self:
        """Return a copy with the given fields replaced."""
        return replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        """Return plain data (for the project file / RPC)."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Rebuild from `to_dict()` data; unknown keys are an error."""
        known = set(cls.__dataclass_fields__)
        unknown = set(data) - known
        if unknown:
            raise InvalidConfigError(
                f"Unknown file config field(s): {sorted(unknown)}."
            )
        return cls(**data)


#: Which `FileConfig` fields matter for each file type (others are ignored).
FILE_TYPE_CONFIG: dict[FileType, tuple[str, ...]] = {
    FileType.XLS: ("decimal", "sheet_name"),
    FileType.CSV: ("decimal", "sep", "quotechar"),
}


@dataclass(frozen=True)
class ColumnSpec:
    """One column of a sheet: position, spreadsheet letter, chosen name.

    `index` (0-based) is the column *id* used everywhere downstream;
    `label` is its spreadsheet letter ("A", "B", ..., "AA"); `name` is the
    user's (or auto-detected) heading, or ``None`` if unset.
    """

    index: int
    label: str
    name: str | None = None

    @property
    def display_name(self) -> str:
        """The name to show: the chosen one, else the spreadsheet letter."""
        return self.name if self.name else self.label
