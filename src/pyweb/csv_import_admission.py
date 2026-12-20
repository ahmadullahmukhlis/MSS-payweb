"""Validate CSV inputs before returning any records to callers."""
import csv
import io
from .csv_records import validate_header


def admit_csv(text, *, header, max_bytes=1048576, max_rows=1000,
              max_cell_bytes=4096, delimiter=",", allow_blank=True):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 10485760:
        raise ValueError("Invalid byte budget")
    if type(max_rows) is not int or not 0 <= max_rows <= 100000:
        raise ValueError("Invalid row budget")
    if type(max_cell_bytes) is not int or not 1 <= max_cell_bytes <= max_bytes:
        raise ValueError("Invalid cell budget")
    if delimiter not in (",", ";", "\t", "|") or type(allow_blank) is not bool:
        raise ValueError("Invalid CSV policy")
    if not isinstance(text, str):
        raise TypeError("Expected CSV text")
    if len(text.encode("utf-8")) > max_bytes:
        raise ValueError("CSV byte budget exceeded")
    header = validate_header(header)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        actual = next(reader, None)
        if actual is None or tuple(actual) != header:
            raise ValueError("Unexpected CSV header")
        result = []
        for row in reader:
            if len(result) >= max_rows:
                raise ValueError("CSV row budget exceeded")
            if len(row) != len(header):
                raise ValueError("CSV row width mismatch")
            if any(len(cell.encode("utf-8")) > max_cell_bytes for cell in row):
                raise ValueError("CSV cell budget exceeded")
            if not allow_blank and any(not cell.strip() for cell in row):
                raise ValueError("Blank CSV cell")
            result.append(dict(zip(header, row, strict=True)))
        return result
    except csv.Error as exc:
        raise ValueError("Malformed CSV input") from exc
