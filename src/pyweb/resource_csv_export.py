"""Preflighted CSV downloads built exclusively from public Resource schemas."""
import csv
import io
import math
import re
import unicodedata
from dataclasses import dataclass
from itertools import islice

from starlette.responses import Response
from .resources import Resource
from .orm_tools import sync_call


@dataclass(frozen=True)
class CsvColumn:
    field: str
    heading: str
    formatter: object = None


def _cell(value, maximum):
    if value is None:
        return ""
    if type(value) in (int, bool):
        value = str(value)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Invalid CSV number")
        value = str(value)
    elif type(value) is str:
        if len(value) > maximum or "\x00" in value:
            raise ValueError("Invalid CSV cell")
        # Spreadsheet formula guards apply to text, not typed numeric values.
        index = 0
        while index < len(value) and (
            value[index].isspace() or unicodedata.category(value[index]) in ("Cc", "Cf")
        ):
            index += 1
        if value[index:].startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
            value = "'" + value
    else:
        raise ValueError("CSV cells must be scalar")
    if len(value.encode("utf-8")) > maximum:
        raise ValueError("CSV cell exceeds budget")
    return value


class ResourceCsvExport:
    def __init__(self, resource, columns, *, max_rows=1000, max_bytes=1048576,
                 max_cell_bytes=8192, delimiter=",", bom=False):
        if not isinstance(resource, type) or not issubclass(resource, Resource):
            raise TypeError("Resource subclass required")
        if not isinstance(columns, (tuple, list)) or not 1 <= len(columns) <= 100:
            raise ValueError("Invalid CSV columns")
        if (type(max_rows) is not int or not 0 <= max_rows <= 100000
                or type(max_bytes) is not int or not 1 <= max_bytes <= 16777216
                or type(max_cell_bytes) is not int or not 1 <= max_cell_bytes <= 65536
                or delimiter not in (",", ";", "\t") or type(bom) is not bool):
            raise ValueError("Invalid CSV policy")
        public = {field.serialization_alias or field.alias or name
                  for name, field in resource.schema.model_fields.items() if field.exclude is not True}
        for column in columns:
            if (not isinstance(column, CsvColumn) or not isinstance(column.field, str)
                    or column.field not in public or not isinstance(column.heading, str)
                    or not column.heading.strip() or len(column.heading) > 256
                    or column.formatter is not None and not callable(column.formatter)):
                raise ValueError("Invalid public CSV column")
        if len({c.field for c in columns}) != len(columns) or len({c.heading for c in columns}) != len(columns):
            raise ValueError("Duplicate CSV column")
        self.resource, self.columns = resource, tuple(columns)
        self.max_rows, self.max_bytes = max_rows, max_bytes
        self.max_cell_bytes, self.delimiter, self.bom = max_cell_bytes, delimiter, bom

    def render(self, records, *, actor, authorize):
        """Authorize before formatting and return no partial document on failure."""
        if actor is None or not callable(authorize):
            raise PermissionError("Export denied")
        result = bytearray(b"\xef\xbb\xbf" if self.bom else b"")
        if len(result) > self.max_bytes:
            raise ValueError("CSV export exceeds budget")
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer, delimiter=self.delimiter)

        def append(values):
            writer.writerow([_cell(v, self.max_cell_bytes) for v in values])
            raw = buffer.getvalue().encode("utf-8")
            if len(result) + len(raw) > self.max_bytes:
                raise ValueError("CSV export exceeds budget")
            result.extend(raw)
            buffer.seek(0)
            buffer.truncate(0)

        append([c.heading for c in self.columns])
        for index, record in enumerate(islice(records, self.max_rows + 1)):
            if index >= self.max_rows:
                raise ValueError("CSV row budget exceeded")
            if sync_call(authorize, actor, record) is not True:
                raise PermissionError("Export denied")
            public = self.resource.item(record)
            values = []
            for column in self.columns:
                if column.field not in public:
                    raise ValueError("Missing public CSV field")
                value = public[column.field]
                if column.formatter is not None:
                    value = sync_call(column.formatter, value)
                values.append(value)
            append(values)
        return bytes(result)

    def response(self, records, filename, *, actor, authorize):
        if not isinstance(filename, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.csv", filename):
            raise ValueError("Invalid CSV filename")
        raw = self.render(records, actor=actor, authorize=authorize)
        return Response(raw, media_type="text/csv", headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        })
