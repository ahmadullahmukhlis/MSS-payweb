"""Compose typed ordinary fields and indexed repeaters into one form contract."""
from types import MappingProxyType
from urllib.parse import urlencode

from .form_nested_fields import NestedForm
from .form_indexed_repeater import IndexedFormRepeater
from .form_urlencoded import FormData
from .orm_tools import sync_call


class CompositeForm(NestedForm):
    """Decode mixed browser form payloads without implicit field admission."""

    def __init__(self, fields=None, *, repeaters=(), rules=(), maximum_rows=200,
                 maximum_pairs=1000):
        if not isinstance(repeaters, (list, tuple)) or len(repeaters) > 20:
            raise ValueError("Invalid repeater inventory")
        if not isinstance(rules, (list, tuple)) or len(rules) > 32 or not all(callable(fn) for fn in rules):
            raise ValueError("Invalid cross-field rules")
        if type(maximum_rows) is not int or not 1 <= maximum_rows <= 1000:
            raise ValueError("Invalid total row budget")
        if type(maximum_pairs) is not int or not 1 <= maximum_pairs <= 1000:
            raise ValueError("Invalid field budget")
        self.normal = NestedForm(fields) if fields else None
        groups = {}
        roots = {path[0] for path in self.normal.paths.values()} if self.normal else set()
        for repeater in repeaters:
            if not isinstance(repeater, IndexedFormRepeater):
                raise TypeError("Expected IndexedFormRepeater")
            if repeater.name in roots or repeater.name in groups:
                raise ValueError("Conflicting form roots")
            groups[repeater.name] = repeater
        if not self.normal and not groups:
            raise ValueError("Empty composite schema")
        if sum(group.minimum_rows for group in groups.values())>maximum_rows:
            raise ValueError("Minimum repeater rows exceed composite budget")
        self.repeaters = MappingProxyType(groups)
        self.rules = tuple(rules)
        self.maximum_rows = maximum_rows
        self.maximum_pairs = maximum_pairs

    @staticmethod
    def _form(pairs):
        return FormData(urlencode(pairs).encode("ascii"), max_bytes=1048576, max_fields=1000)

    def decode(self, form):
        if not isinstance(form, FormData):
            raise TypeError("Expected FormData")
        pairs = form.pairs()
        if len(pairs) > self.maximum_pairs:
            raise ValueError("Composite field budget exceeded")
        normal = []
        groups = {name: [] for name in self.repeaters}
        indices = set()
        for name, value in pairs:
            root = name.split("[", 1)[0]
            if root in self.repeaters:
                index, _ = self.repeaters[root]._split(name)
                indices.add((root, index))
                if len(indices) > self.maximum_rows:
                    raise ValueError("Composite row budget exceeded")
                groups[root].append((name, value))
            elif self.normal and name in self.normal.wire_names:
                normal.append((name, value))
            else:
                raise ValueError("Unexpected composite field")
        result = self.normal.decode(self._form(normal)) if self.normal else {}
        for name, repeater in self.repeaters.items():
            result.update(repeater.decode(self._form(groups[name])))
        from copy import deepcopy
        for rule in self.rules:
            if sync_call(rule, deepcopy(result)) is not True:
                raise ValueError("Composite form rule failed")
        return result
