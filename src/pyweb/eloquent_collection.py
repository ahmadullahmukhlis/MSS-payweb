"""Identity-aware model collections, with no implicit attribute or relation IO."""
from collections.abc import Mapping
from itertools import islice
from sqlalchemy import inspect
from sqlalchemy.orm.attributes import NO_VALUE

from .collections import Collection
from .orm_tools import sync_call


class EloquentCollection(Collection):
    """Homogeneous mapped records; ordinary transformations may return Collection."""

    def __init__(self, items=(), *, model=None, maximum=100000):
        if type(maximum) is not int or not 1 <= maximum <= 100000:
            raise ValueError("Invalid collection budget")
        rows = tuple(islice(items, maximum + 1))
        if len(rows) > maximum:
            raise ValueError("Model collection budget exceeded")
        from .eloquent import EloquentModel
        if model is None and rows:
            model = type(rows[0])
        if model is not None and (not isinstance(model, type) or not issubclass(model, EloquentModel)):
            raise TypeError("Expected Eloquent model class")
        if any(type(row) is not model for row in rows):
            raise TypeError("Expected homogeneous Eloquent models")
        self.model = model
        super().__init__(rows)

    def _new(self, rows):
        return type(self)(rows, model=self.model)

    def __getitem__(self, index):
        return self._new(self._items[index]) if isinstance(index, slice) else self._items[index]

    def _identity(self, row):
        state = inspect(row)
        if state.identity is None or state.deleted or state.was_deleted:
            raise ValueError("Persisted model identity required")
        return state.identity[0] if len(state.identity) == 1 else tuple(state.identity)

    def _context(self, rows):
        """Do not combine persisted rows from different sessions implicitly."""
        sessions = set()
        detached = False
        for row in rows:
            state = inspect(row)
            if state.identity is not None:
                if state.session is None:
                    detached = True
                else:
                    sessions.add(state.session)
        if len(sessions) > 1 or (detached and sessions):
            raise ValueError("Ambiguous model identity context")

    def _keys(self, keys):
        from sqlalchemy import inspect
        if self.model is None:
            return tuple(islice(keys, 100001))
        width = len(inspect(self.model).primary_key)
        result = tuple(islice(keys, 100001))
        if len(result) > 100000:
            raise ValueError("Identity budget exceeded")
        for key in result:
            parts = key if isinstance(key, tuple) else (key,)
            if len(parts) != width or any(v is None for v in parts):
                raise ValueError("Invalid model identity")
            hash(key)
        return result

    def model_keys(self):
        self._context(self)
        return [self._identity(row) for row in self]

    def get_dictionary(self):
        self._context(self)
        return {self._identity(row): row for row in self}

    def find(self, identity, default=None):
        self._keys((identity,))
        return self.get_dictionary().get(identity, default)

    def find_or_fail(self, identity):
        missing = object()
        result = self.find(identity, missing)
        if result is missing:
            raise LookupError("Model not found in collection")
        return result

    def find_many(self, identities):
        keys = self._keys(identities)
        rows = self.get_dictionary()
        return self._new(rows[key] for key in keys if key in rows)

    def contains_model(self, model):
        if type(model) is not self.model:
            return False
        self._context((*self, model))
        return self._identity(model) in self.get_dictionary()

    def contains_key(self, key):
        return self.find(key) is not None

    def only_keys(self, keys):
        keys = set(self._keys(keys))
        self._context(self)
        return self._new(row for row in self if self._identity(row) in keys)

    def except_keys(self, keys):
        keys = set(self._keys(keys))
        self._context(self)
        return self._new(row for row in self if self._identity(row) not in keys)

    def unique_models(self):
        return self._new(self.get_dictionary().values())

    def _other(self, other):
        if isinstance(other, EloquentCollection) and other.model not in (None, self.model):
            raise TypeError("Incompatible model collections")
        rows = self._new(other)
        self._context((*self, *rows))
        return rows

    def merge_models(self, other):
        rows = self.get_dictionary()
        rows.update(self._other(other).get_dictionary())
        return self._new(rows.values())

    def diff_models(self, other):
        return self.except_keys(self._other(other).model_keys())

    def intersect_models(self, other):
        return self.only_keys(self._other(other).model_keys())

    def filter(self, callback=bool):
        return self._new(row for row in self if sync_call(callback, row))

    def reject(self, callback):
        return self.filter(lambda row: not sync_call(callback, row))

    def take(self, n):
        if type(n) is not int:
            raise ValueError("Invalid count")
        return self._new(self._items[:n] if n >= 0 else self._items[n:])

    def skip(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("Invalid count")
        return self._new(self._items[n:])

    def reverse(self):
        return self._new(reversed(self._items))

    def sort_by(self, key=None, *, descending=False):
        if key is None:
            key = self._identity
        elif isinstance(key, str):
            field = key
            key = lambda row: self._loaded(row, field)
        if not callable(key) or type(descending) is not bool:
            raise ValueError("Invalid sorting policy")
        return self._new(sorted(self, key=lambda row: sync_call(key, row), reverse=descending))

    def _loaded(self, row, field):
        state = inspect(row)
        if not isinstance(field, str) or field not in state.mapper.column_attrs:
            raise ValueError("Unknown mapped field")
        if field not in row.attributes_to_dict():
            raise ValueError("Field is hidden or not loaded")
        value = state.attrs[field].loaded_value
        if value is NO_VALUE:
            raise ValueError("Field is not loaded")
        return value

    def pluck(self, key):
        return Collection(self._loaded(row, key) for row in self)

    def where(self, key, value):
        return self.filter(lambda row: self._loaded(row, key) == value)

    def where_in(self, key, values):
        choices = tuple(islice(values, 100001))
        if len(choices) > 100000:
            raise ValueError("Selection budget exceeded")
        return self.filter(lambda row: self._loaded(row, key) in choices)

    def where_not_in(self, key, values):
        choices = tuple(islice(values, 100001))
        if len(choices) > 100000:
            raise ValueError("Selection budget exceeded")
        return self.filter(lambda row: self._loaded(row, key) not in choices)

    def where_null(self, key):
        return self.where(key, None)

    def where_not_null(self, key):
        return self.filter(lambda row: self._loaded(row, key) is not None)

    def to_base(self):
        return Collection(self)

    def to_dicts(self, *, include=None):
        return [row.attributes_to_dict(include=include) for row in self]

    def to_json(self, *, include=None):
        return "[" + ",".join(row.to_json(include=include) for row in self) + "]"

    def map(self, callback):
        rows = [sync_call(callback, row) for row in self]
        if all(type(row) is self.model for row in rows):
            return self._new(rows)
        return Collection(rows)

    def chunk(self, size):
        if type(size) is not int or size < 1:
            raise ValueError("Invalid chunk size")
        return Collection(self._new(self._items[i:i+size]) for i in range(0, len(self), size))
