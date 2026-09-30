"""Errors raised by datahandling.

Every problem a user can cause (wrong file, bad settings) is a
`DataHandlingError` whose message is safe to show as-is; anything else that
escapes is a bug. Callers can therefore classify by ``except
DataHandlingError`` alone.
"""


class DataHandlingError(Exception):
    """Base class; the message is safe to display verbatim."""


class UnknownFileTypeError(DataHandlingError):
    """The file type could not be determined from the file name."""


class UnsupportedFormatError(DataHandlingError):
    """The file is in a format that cannot be read (e.g. legacy ``.xls``)."""


class InvalidConfigError(DataHandlingError):
    """A `FileConfig` value is out of range or unusable."""


class EmptyDataError(DataHandlingError):
    """The file (or sheet) contains no data."""


class ReadError(DataHandlingError):
    """The file could not be read with the requested configuration."""


class CsvFormatError(DataHandlingError):
    """The CSV's structure could not be determined."""


class ExcelReadError(DataHandlingError):
    """The workbook is damaged or not an Excel workbook."""


class SheetNotFoundError(ExcelReadError):
    """The requested sheet (by name or index) does not exist."""
