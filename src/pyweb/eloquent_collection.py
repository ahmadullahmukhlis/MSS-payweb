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
        if len(sessions) > 1 or (detached and len(rows) > 1):
            raise ValueError("Ambiguous model identity context")

    def _keys(self, keys):
        from sqlalchemy import inspect
        if self.model is None:
            result = tuple(islice(keys, 100001))
            if len(result) > 100000:
                raise ValueError("Identity budget exceeded")
            return result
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

    def _active_rows(self, session):
        from sqlalchemy.orm import Session
        if not isinstance(session, Session) or not session.in_transaction():
            raise RuntimeError("Active ORM session required")
        for row in self:
            state = inspect(row)
            if state.session is not session or not state.persistent or row in session.deleted:
                raise RuntimeError("Collection requires attached persistent rows")
        return self.model_keys()

    def _batches(self, keys):
        for start in range(0, len(keys), 500):
            yield list(dict.fromkeys(keys[start:start + 500]))

    def _reload(self, session, relations=(), *, missing_only=False, include_deleted=False):
        from .relationships import related_loader
        from .database import SoftDeletes
        keys = self._active_rows(session)
        if not isinstance(relations, (tuple, list)) or len(relations) > 32:
            raise ValueError("Invalid relationship selection")
        if any(not isinstance(name, str) for name in relations):
            raise ValueError("Invalid relationship selection")
        if type(include_deleted) is not bool:
            raise ValueError("Invalid soft-delete policy")
        if self.model is None:
            return self._new(())
        for name in relations:
            related_loader(self.model, name, include_deleted=include_deleted)
            if missing_only and "." in name:
                raise ValueError("load_missing accepts direct relationships only")
        found = {}
        for batch in self._batches(keys):
            query = self.model.query(session).where_keys(batch)
            if include_deleted and issubclass(self.model, SoftDeletes):
                query = query.with_trashed()
            if not missing_only:
                for name in relations:
                    query = query.with_scoped_related(name, include_deleted=include_deleted)
                statement = query._select().execution_options(populate_existing=True)
                result = session.scalars(statement).unique()
                try:
                    found.update((self._identity(row), row) for row in result)
                finally:
                    result.close()
            else:
                result = session.scalars(query._select()).unique()
                try:
                    found.update((self._identity(row), row) for row in result)
                finally:
                    result.close()
        if missing_only:
            for name in relations:
                pending = [key for key, row in found.items() if name in inspect(row).unloaded]
                for batch in self._batches(pending):
                    query = self.model.query(session).where_keys(batch)
                    if include_deleted and issubclass(self.model, SoftDeletes):
                        query = query.with_trashed()
                    query = query.with_scoped_related(name, include_deleted=include_deleted)
                    result = session.scalars(query._select()).unique()
                    try:
                        list(result)
                    finally:
                        result.close()
        return self._new(found[key] for key in keys if key in found)

    def load(self, *relations, session, include_deleted=False):
        """Refresh selected relationships in bounded scoped queries."""
        return self._reload(session, relations, include_deleted=include_deleted)

    def load_missing(self, *relations, session, include_deleted=False):
        """Eager-load only unloaded direct relationships."""
        return self._reload(session, relations, missing_only=True, include_deleted=include_deleted)

    def fresh(self, *, session, relations=(), include_deleted=False):
        """Return current visible rows in their original order."""
        return self._reload(session, relations, include_deleted=include_deleted)

    def refresh(self, *, session, relations=(), include_deleted=False):
        """Refresh in place; raise if any row is no longer in scope."""
        result = self.fresh(session=session, relations=relations, include_deleted=include_deleted)
        if len(result) != len(self):
            raise LookupError("Collection contains missing or out-of-scope rows")
        return self

    def to_query(self, *, session):
        """Build an identity-scoped query; large sets must be chunked first."""
        keys = self._active_rows(session)
        if self.model is None:
            raise ValueError("Collection model required")
        if len(keys) > 500:
            raise ValueError("Chunk collection before building query")
        return self.model.query(session).where_keys(list(dict.fromkeys(keys)))

    def only_attributes(self, fields):
        return Collection(self.to_dicts(include=fields))

    def except_attributes(self, fields):
        if not isinstance(fields, (list, tuple)) or any(not isinstance(x, str) for x in fields):
            raise ValueError("Invalid field selection")
        excluded = set(fields)
        return Collection({k: v for k, v in row.items() if k not in excluded} for row in self.to_dicts())

    def model_count(self):
        return len(self.get_dictionary())

    def key_by_identity(self):
        return self.get_dictionary()

    def partition_models(self, callback):
        yes, no = [], []
        for row in self:
            (yes if sync_call(callback, row) else no).append(row)
        return self._new(yes), self._new(no)

    def group_by_attribute(self, field):
        groups = {}
        for row in self:
            groups.setdefault(self._loaded(row, field), []).append(row)
        return {key: self._new(rows) for key, rows in groups.items()}

    def visible_attributes(self, fields):
        """Limit output to selected public fields without exposing hidden values."""
        return self.only_attributes(fields)

    def hidden_attributes(self, fields):
        """Exclude fields from output without mutating shared model visibility."""
        return self.except_attributes(fields)

    def unique(self, key=None):
        if key is None:
            return self.unique_models()
        seen = set()
        rows = []
        for row in self:
            value = sync_call(key, row) if callable(key) else self._loaded(row, key)
            if value not in seen:
                seen.add(value)
                rows.append(row)
        return self._new(rows)

    def diff(self, items, *, key=None):
        if key is None:
            return self.diff_models(items)
        other = self._other(items)
        select = key if callable(key) else lambda row: self._loaded(row, key)
        values = {sync_call(select, row) for row in other}
        return self.filter(lambda row: sync_call(select, row) not in values)

    def intersect(self, items, *, key=None):
        if key is None:
            return self.intersect_models(items)
        other = self._other(items)
        select = key if callable(key) else lambda row: self._loaded(row, key)
        values = {sync_call(select, row) for row in other}
        return self.filter(lambda row: sync_call(select, row) in values)

    def merge(self, items):
        return self.merge_models(items)

    def contains(self, value):
        if callable(value):
            return any(sync_call(value, row) for row in self)
        if self.model is not None and isinstance(value, self.model):
            return self.contains_model(value)
        return self.contains_key(value)

    def slice(self, offset, length=None):
        if type(offset) is not int or (length is not None and (type(length) is not int or length < 0)):
            raise ValueError("Invalid slice")
        start = max(0, len(self) + offset) if offset < 0 else offset
        return self._new(self._items[start:] if length is None else self._items[start:start + length])

    def take_last(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("Invalid count")
        return self._new(self._items[-n:] if n else ())

    def skip_last(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("Invalid count")
        return self._new(self._items[:-n] if n else self._items)
