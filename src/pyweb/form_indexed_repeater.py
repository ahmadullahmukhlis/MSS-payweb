"""Typed, explicitly declared indexed HTML form repeaters."""
import re
from urllib.parse import urlencode

from .form_nested_fields import NestedForm
from .form_urlencoded import FormData

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,31}")
_RESERVED = {"__proto__", "constructor", "prototype"}


class IndexedFormRepeater(NestedForm):
    """Decode items[0][name], items[1][name], etc. into a typed row list.

    Uses the existing NestedForm authorization and HTTP intake dependency.
    Row indices are canonical, zero-based and contiguous, regardless of wire order.
    """

    def __init__(self, name, fields, *, minimum_rows=0, maximum_rows=100,
                 max_pairs_per_row=100, unique_by=None):
        if not isinstance(name, str) or not _NAME.fullmatch(name) or name in _RESERVED:
            raise ValueError("Invalid repeater name")
        if (type(minimum_rows) is not int or type(maximum_rows) is not int
                or not 0 <= minimum_rows <= maximum_rows <= 1000
                or maximum_rows == 0):
            raise ValueError("Invalid repeater row limits")
        if type(max_pairs_per_row) is not int or not 1 <= max_pairs_per_row <= 1000:
            raise ValueError("Invalid per-row field limit")
        super().__init__(fields)
        unique_fields = () if unique_by is None else (unique_by,) if isinstance(unique_by, str) else unique_by
        if (not isinstance(unique_fields,(tuple,list)) or len(unique_fields)>8
                or any(not isinstance(key,str) or key not in self.fields or self.fields[key].multiple for key in unique_fields)
                or len(set(unique_fields))!=len(unique_fields) or (unique_by is not None and not unique_fields)):
            raise ValueError("Unique key must identify declared scalar fields")
        self.unique_fields=tuple(unique_fields)
        self.name = name
        self.minimum_rows = minimum_rows
        self.maximum_rows = maximum_rows
        self.max_pairs_per_row = max_pairs_per_row
        self.unique_by = unique_by
        self._indexed = re.compile(re.escape(name) + r"\[(0|[1-9][0-9]{0,3})\]\[([^\[\]]+)\](.*)")

    def _split(self, wire_name):
        match = self._indexed.fullmatch(wire_name)
        if match is None:
            raise ValueError("Unexpected repeater field")
        index = int(match[1])
        if index >= self.maximum_rows:
            raise ValueError("Repeater index exceeds row limit")
        name = match[2] + match[3]
        if name not in self.wire_names:
            raise ValueError("Unexpected repeater row field")
        return index, name

    def _unique(self, rows):
        if not self.unique_fields:
            return
        seen = set()
        for row in rows:
            parts=[]
            for key in self.unique_fields:
                value=row
                for segment in self.paths[key]:
                    if not isinstance(value,dict) or segment not in value:
                        raise ValueError("Repeater unique key missing")
                    value=value[segment]
                parts.append(value)
            value=tuple(parts)
            try:
                if value in seen:
                    raise ValueError("Duplicate repeater unique key")
                seen.add(value)
            except TypeError:
                raise ValueError("Repeater unique key must be hashable") from None

    def decode(self, form):
        if not isinstance(form, FormData):
            raise TypeError("Expected FormData")
        grouped = {}
        for wire_name, value in form.pairs():
            index, name = self._split(wire_name)
            pairs = grouped.setdefault(index, [])
            if len(pairs) >= self.max_pairs_per_row:
                raise ValueError("Repeater row field limit exceeded")
            pairs.append((name, value))
        count = len(grouped)
        if count < self.minimum_rows:
            raise ValueError("Too few repeater rows")
        if set(grouped) != set(range(count)):
            raise ValueError("Repeater indices must be contiguous")
        rows = []
        for index in range(count):
            raw = urlencode(grouped[index]).encode("ascii")
            row_form = FormData(raw, max_bytes=1048576, max_fields=self.max_pairs_per_row)
            rows.append(super().decode(row_form))
        self._unique(rows)
        return {self.name: rows}
