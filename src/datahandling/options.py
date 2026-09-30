"""Choices offered for CSV parsing, as plain data."""

FILE_SEP_OPTIONS: dict[str, str] = {
    ",": "Comma (,)",
    ";": "Semicolon (;)",
    "\t": "Tab",
}

# The old labels were swapped ('"' said "Single quote", "'" said "Double").
FILE_QUOTE_OPTIONS: dict[str, str] = {
    '"': 'Double quote (")',
    "'": "Single quote (')",
}
