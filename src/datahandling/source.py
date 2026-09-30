"""A file as the library sees it: a name and its bytes. No filesystem."""

import io
from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath

from datahandling.errors import UnknownFileTypeError, UnsupportedFormatError
from datahandling.types import FileType

_EXCEL_SUFFIXES = {".xlsx", ".xlsm"}
_CSV_SUFFIXES = {".csv", ".tsv", ".ssv"}
#: Magic bytes of a legacy OLE2 compound file (``.xls``, old ``.doc``, ...).
_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def detect_file_type(name: str) -> FileType:
    """Determine the file type from the name's suffix (case-insensitive)."""
    suffix = PurePosixPath(_basename(name)).suffix.lower()
    if suffix in _EXCEL_SUFFIXES or suffix == ".xls":
        return FileType.XLS
    if suffix in _CSV_SUFFIXES:
        return FileType.CSV
    raise UnknownFileTypeError(
        f"The file type of {_basename(name)!r} could not be determined "
        "from its ending. Supported: .xlsx, .csv, .tsv, .ssv."
    )


def _basename(name: str) -> str:
    # Browsers give bare names, but be safe with either separator style.
    return PureWindowsPath(name).name or name


@dataclass(frozen=True)
class DataSource:
    """The name and content of a file. Immutable and cheap to cache."""

    name: str
    data: bytes
    file_type: FileType | None = None

    def __post_init__(self) -> None:
        """Normalise the content and resolve the file type."""
        object.__setattr__(self, "data", bytes(self.data))
        if self.file_type is None:
            object.__setattr__(self, "file_type", detect_file_type(self.name))
        elif not isinstance(self.file_type, FileType):
            object.__setattr__(self, "file_type", FileType(self.file_type))

    @property
    def title(self) -> str:
        """A short label for the file: its name without any directory."""
        return _basename(self.name)

    def stream(self) -> io.BytesIO:
        """Return a fresh stream positioned at the start.

        A new one per read: a failed parse leaves a stream at a stale offset
        (the old library re-read from there on retry).
        """
        return io.BytesIO(self.data)

    def check_readable(self) -> None:
        """Raise `UnsupportedFormatError` for content we cannot read."""
        if self.file_type is FileType.XLS and self.data.startswith(
            _OLE2_MAGIC
        ):
            raise UnsupportedFormatError(
                "Legacy Excel files (.xls) cannot be read. Please save the "
                "workbook as .xlsx and import that instead."
            )
