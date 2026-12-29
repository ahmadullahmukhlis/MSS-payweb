"""Eloquent-style model facade with explicit, owner-local transaction scope."""
from contextlib import contextmanager
from contextvars import ContextVar
from threading import get_ident
from asyncio import current_task
from sqlalchemy import inspect
from .database import Model, Database

_scope=ContextVar("pyweb_eloquent_scope",default=None)
_MISSING=object()

def _owner():
    try: task=current_task()
    except RuntimeError: task=None
    return get_ident(),task

def _session(session=None):
    if session is not None:return session
    scope=_scope.get()
    if scope is None or not scope["active"] or scope["owner"]!=_owner():
        raise RuntimeError("Use Eloquent.transaction(db) or provide a session")
    return scope["session"]

class Eloquent:
    @staticmethod
    @contextmanager
    def transaction(db):
        if not isinstance(db,Database):raise TypeError("Expected PyWeb Database")
        existing=_scope.get()
        if existing is not None and existing["active"] and existing["owner"]==_owner():
            if existing.get("database") is not db:
                raise RuntimeError("Cannot switch databases inside an Eloquent transaction")
            from .orm_tools import savepoint
            with savepoint(existing["session"]) as session:
                yield session
            return
        with db.transaction() as session:
            scope={"session":session,"owner":_owner(),"active":True,"database":db}
            token=_scope.set(scope)
            try:yield session
            finally:
                scope["active"]=False
                _scope.reset(token)

class EloquentModel(Model):
    """Opt-in mapped base; preserves explicit-session query and CRUD calls."""
    __abstract__=True
    __fillable__=()

    @classmethod
    def query(cls,session=None):
        return super().query(_session(session))

    @classmethod
    def all(cls,session=None):
        return cls.query(session).get()

    @classmethod
    def where(cls,column,value,*,session=None):
        if column not in inspect(cls).column_attrs:raise ValueError("Unknown mapped column")
        return cls.query(session).where(column,value)

    @classmethod
    def find(cls,session_or_id=_MISSING,id=_MISSING,*,session=None):
        if id is not _MISSING and session_or_id is not _MISSING:
            if session is not None:raise TypeError("Duplicate session")
            return cls.query(session_or_id).where_key(id).first()
        key=id if id is not _MISSING else session_or_id
        if key is _MISSING:raise TypeError("Missing primary key")
        return cls.query(session).where_key(key).first()

    @classmethod
    def create(cls,session=None,**data):
        allowed=set(cls.__fillable__)
        if set(data)-allowed or set(data)-set(inspect(cls).column_attrs.keys()):
            raise ValueError("Unfillable model attributes")
        return super().create(_session(session),**data)

    def save(self,session=None):
        return super().save(_session(session))

    def delete(self,session=None,*,force=False):
        return super().delete(_session(session),force=force)


    @classmethod
    def update_matching(cls, *criteria, values, session=None):
        """Update explicitly selected rows using the model's writable fields."""
        if not criteria:
            raise ValueError("Explicit selection required")
        return cls.query(session).filter(*criteria).bulk_update(values, allowed=cls._creation_fields())

    @classmethod
    def delete_matching(cls, *criteria, session=None):
        """Delete selected rows using the query's soft-delete policy."""
        if not criteria:
            raise ValueError("Explicit selection required")
        return cls.query(session).filter(*criteria).bulk_delete()

    @classmethod
    def find_or_fail(cls, identity, *, session=None):
        return cls.query(session).where_key(identity).first_or_fail()

    @classmethod
    def find_many(cls, identities, *, session=None):
        return cls.query(session).where_keys(identities).get()

    @classmethod
    def first(cls, *, session=None):
        return cls.query(session).first()

    @classmethod
    def count(cls, *, session=None):
        return cls.query(session).count()

    @classmethod
    def exists(cls, *, session=None):
        return cls.query(session).exists()

    @classmethod
    def with_related(cls, *names, session=None):
        return cls.query(session).with_related(*names)

    @classmethod
    def where_has(cls, name, *criteria, session=None, include_deleted=False):
        return cls.query(session).where_has(name, *criteria, include_deleted=include_deleted)

    @classmethod
    def with_trashed(cls, *, session=None):
        return cls.query(session).with_trashed()

    @classmethod
    def only_trashed(cls, *, session=None):
        return cls.query(session).only_trashed()

    @classmethod
    def paginate(cls, page=1, per_page=20, *, session=None):
        return cls.query(session).page(page=page, per_page=per_page)

    @classmethod
    def simple_paginate(cls, page=1, per_page=20, *, session=None):
        """Return a bounded page without counting all matching records."""
        query = cls.query(session)
        for key in inspect(cls).primary_key:
            query = query.order_by(inspect(cls).get_property_by_column(key).key)
        return query.simple_page(page, per_page)

    @classmethod
    def paginate_with_total(cls, page=1, per_page=20, *, session=None):
        """Return records and total with deterministic primary-key ordering."""
        query = cls.query(session)
        for key in inspect(cls).primary_key:
            query = query.order_by(inspect(cls).get_property_by_column(key).key)
        return query.page(page, per_page)

    @classmethod
    def _query_column(cls, name):
        if not isinstance(name, str) or name not in inspect(cls).column_attrs:
            raise ValueError("Unknown mapped column")
        return name

    @classmethod
    def where_in(cls, column, values, *, session=None):
        return cls.query(session).where_in(cls._query_column(column), values)

    @classmethod
    def where_not_in(cls, column, values, *, session=None):
        return cls.query(session).where_not_in(cls._query_column(column), values)

    @classmethod
    def where_null(cls, column, *, session=None):
        return cls.query(session).where_null(cls._query_column(column))

    @classmethod
    def where_not_null(cls, column, *, session=None):
        return cls.query(session).where_not_null(cls._query_column(column))

    @classmethod
    def where_between(cls, column, lower, upper, *, session=None):
        return cls.query(session).where_between(cls._query_column(column), lower, upper)

    @classmethod
    def order_by(cls, column, descending=False, *, session=None):
        return cls.query(session).order_by(cls._query_column(column), descending=descending)

    @classmethod
    def latest(cls, column="created_at", *, session=None):
        return cls.query(session).latest(cls._query_column(column))

    @classmethod
    def oldest(cls, column="created_at", *, session=None):
        return cls.query(session).oldest(cls._query_column(column))

    @classmethod
    def pluck(cls, column, *, session=None):
        return cls.query(session).pluck(cls._query_column(column))

    @classmethod
    def sole(cls, *, session=None):
        return cls.query(session).sole()

    @classmethod
    def fillable_fields(cls):
        from .model_tools import fillable_fields
        return fillable_fields(cls)

    @classmethod
    def is_fillable(cls, key):
        from .model_tools import is_fillable
        return is_fillable(cls, key)

    @classmethod
    def unfillable_fields(cls, values):
        from .model_tools import unfillable_fields
        return unfillable_fields(cls, values)

    @classmethod
    def fillable_values(cls, values):
        from .model_tools import fillable_values
        return fillable_values(cls, values)

    @classmethod
    def has_fillable_fields(cls, *keys):
        from .model_tools import has_fillable_fields
        return has_fillable_fields(cls, *keys)

    @classmethod
    def missing_fillable_fields(cls, values):
        from .model_tools import missing_fillable_fields
        return missing_fillable_fields(cls, values)

    @classmethod
    def fillable_cast_names(cls):
        from .model_tools import fillable_cast_names
        return fillable_cast_names(cls)

    @classmethod
    def fillable_column_metadata(cls):
        from .model_tools import fillable_column_metadata
        return fillable_column_metadata(cls)

    @classmethod
    def fillable_required(cls):
        from .model_tools import fillable_required
        return fillable_required(cls)

    @classmethod
    def fillable_select_casts(cls, keys):
        from .model_tools import fillable_select_casts
        return fillable_select_casts(cls, keys)

    def fill(self, values, *, allowed=None):
        fields = set(self.__fillable__)
        if allowed is not None:
            fields.intersection_update(allowed)
        return super().fill(values, allowed=fields)

    def assignment_diff(self, values):
        from .model_tools import assignment_diff
        return assignment_diff(self, values)

    def fillable_changed_fields(self, values):
        from .model_tools import fillable_changed_fields
        return fillable_changed_fields(self, values)

    def fillable_has_changes(self, values):
        from .model_tools import fillable_has_changes
        return fillable_has_changes(self, values)

    def fillable_patch(self, values):
        from .model_tools import fillable_patch
        return fillable_patch(self, values)

    def fillable_compare(self, expected):
        from .model_tools import fillable_compare
        return fillable_compare(self, expected)

    def fillable_assignment_report(self, values):
        from .model_tools import fillable_assignment_report
        return fillable_assignment_report(self, values)

    def update(self, values, *, session=None):
        from .model_lifecycle import _active
        active = _session(session)
        _active(self, active)
        self.fill(values)
        return self.save(active)

    def refresh(self, session=None):
        return super().refresh(_session(session))

    def fresh(self, session=None):
        return super().fresh(_session(session))

    def refresh_fields(self, names, *, session=None):
        """Refresh explicitly selected mapped columns in the active session."""
        from .model_lifecycle import refresh_fields
        return refresh_fields(self, _session(session), names)

    def expire_fields(self, names, *, session=None):
        """Expire explicitly selected mapped columns in the active session."""
        from .model_lifecycle import expire_fields
        return expire_fields(self, _session(session), names)

    def replicate(self, *, allowed=None, overrides=None):
        mapper = inspect(type(self))
        protected = {mapper.get_property_by_column(c).key for c in mapper.primary_key}
        protected |= {"deleted_at", "created_at", "updated_at"}
        fields = set(self.__fillable__) - protected
        if allowed is not None:
            fields.intersection_update(allowed)
        return super().replicate(allowed=fields, overrides=overrides)

    def restore(self, session=None):
        from .database import SoftDeletes
        from .model_lifecycle import _active
        if not isinstance(self, SoftDeletes):
            raise TypeError("Model does not support soft deletes")
        active = _session(session)
        _active(self, active)
        SoftDeletes.restore(self, active)
        return self

    def force_delete(self, session=None):
        return self.delete(session, force=True)

    def is_same_model(self, other):
        """Compare mapped identity, excluding unsaved or deleted instances."""
        if not isinstance(other, EloquentModel):
            return False
        left, right = inspect(self), inspect(other)
        if left.identity_key is None or right.identity_key is None:
            return False
        if left.deleted or right.deleted:
            return False
        if (left.session is not None and self in left.session.deleted) or (right.session is not None and other in right.session.deleted):
            return False
        if left.session is not None and right.session is not None:
            if left.session.get_bind(mapper=left.mapper) is not right.session.get_bind(mapper=right.mapper):
                return False
        elif self is not other:
            return False
        return left.identity_key == right.identity_key

    def is_not_same_model(self, other):
        return not self.is_same_model(other)

    def get_key(self):
        mapper = inspect(type(self))
        values = tuple(getattr(self, mapper.get_property_by_column(c).key)
                       for c in mapper.primary_key)
        return values[0] if len(values) == 1 else values

    @classmethod
    def get_key_names(cls):
        mapper = inspect(cls)
        return tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key)

    def get_original(self, name, default=None):
        if name not in inspect(type(self)).column_attrs:
            raise ValueError("Unknown mapped column")
        return self.original_values().get(name, default)

    def is_dirty(self, *names):
        """Inspect unflushed mapped column changes."""
        from .model_lifecycle import is_dirty
        return is_dirty(self, *names)

    def is_clean(self, *names):
        return not self.is_dirty(*names)

    def get_dirty(self):
        """Return changed loaded attributes, omitting hidden fields."""
        from .model_lifecycle import dirty_values
        visible = self.attributes_to_dict()
        return {key: value for key, value in dirty_values(self).items() if key in visible}

    def get_original_attributes(self):
        """Return known original values without issuing extra queries."""
        from .model_lifecycle import original_values
        visible = self.attributes_to_dict()
        return {key: value for key, value in original_values(self).items() if key in visible}

    @classmethod
    def sum(cls, column, *, session=None):
        return cls.query(session).sum(cls._query_column(column))

    @classmethod
    def avg(cls, column, *, session=None):
        return cls.query(session).average(cls._query_column(column))

    @classmethod
    def min(cls, column, *, session=None):
        return cls.query(session).minimum(cls._query_column(column))

    @classmethod
    def max(cls, column, *, session=None):
        return cls.query(session).maximum(cls._query_column(column))

    @classmethod
    def count_distinct(cls, column, *, session=None):
        return cls.query(session).count_distinct(cls._query_column(column))

    @classmethod
    def count_non_null(cls, column, *, session=None):
        return cls.query(session).count_non_null(cls._query_column(column))

    @classmethod
    def count_null(cls, column, *, session=None):
        return cls.query(session).count_null(cls._query_column(column))

    @classmethod
    def value(cls, column, *, session=None):
        return cls.query(session).value(cls._query_column(column))

    @classmethod
    def distinct_values(cls, column, *, session=None):
        return cls.query(session).distinct_values(cls._query_column(column))

    @classmethod
    def doesnt_exist(cls, *, session=None):
        return cls.query(session).doesnt_exist()

    @classmethod
    def _creation_fields(cls, allowed=None):
        fields = set(cls.__fillable__) & set(inspect(cls).column_attrs.keys())
        mapper = inspect(cls)
        fields -= {mapper.get_property_by_column(c).key for c in mapper.primary_key}
        fields -= {"deleted_at"}
        return fields if allowed is None else fields & set(allowed)

    @classmethod
    def first_or_new(cls, session_or_match=_MISSING, match=_MISSING, defaults=None,
                     *, session=None, allowed=None):
        if session_or_match is not _MISSING and match is not _MISSING:
            if session is not None:
                raise TypeError("Duplicate session")
            session, criteria = session_or_match, match
        else:
            criteria = match if match is not _MISSING else session_or_match
        return super().first_or_new(_session(session), criteria, defaults,
                                    allowed=cls._creation_fields(allowed))

    @classmethod
    def first_or_create(cls, session_or_match=_MISSING, match=_MISSING, defaults=None,
                        *, session=None, allowed=None):
        if session_or_match is not _MISSING and match is not _MISSING:
            if session is not None:
                raise TypeError("Duplicate session")
            session, criteria = session_or_match, match
        else:
            criteria = match if match is not _MISSING else session_or_match
        return super().first_or_create(_session(session), criteria, defaults,
                                       allowed=cls._creation_fields(allowed))

    @classmethod
    def create_or_first(cls, session_or_match=_MISSING, match=_MISSING, defaults=None,
                        *, session=None, allowed=None):
        if session_or_match is not _MISSING and match is not _MISSING:
            if session is not None:
                raise TypeError("Duplicate session")
            session, criteria = session_or_match, match
        else:
            criteria = match if match is not _MISSING else session_or_match
        return super().create_or_first(_session(session), criteria, defaults,
                                       allowed=cls._creation_fields(allowed))

    @classmethod
    def update_or_create(cls, session_or_match=_MISSING, match=_MISSING, values=None,
                         *, session=None, allowed=None):
        if session_or_match is not _MISSING and match is not _MISSING:
            if session is not None:
                raise TypeError("Duplicate session")
            session, criteria = session_or_match, match
        else:
            criteria = match if match is not _MISSING else session_or_match
        return super().update_or_create(_session(session), criteria, values,
                                        allowed=cls._creation_fields(allowed))

    @classmethod
    def make(cls, **values):
        if not set(values) <= cls._creation_fields():
            raise ValueError("Unfillable model attributes")
        return cls(**values)

    def attributes_to_dict(self, *, include=None):
        """Serialize mapped columns without triggering deferred database reads."""
        from sqlalchemy.orm.attributes import NO_VALUE
        from collections.abc import Sequence
        state = inspect(self)
        hidden = set(getattr(self, "__hidden__", ())) | {
            "password", "password_hash", "digest", "secret"
        }
        visible = getattr(self, "__visible__", None)
        names = tuple(state.mapper.column_attrs.keys())
        if include is not None:
            if isinstance(include, (str, bytes)) or not isinstance(include, Sequence):
                raise ValueError("Expected a sequence of mapped field names")
            if any(not isinstance(name, str) or name not in names for name in include):
                raise ValueError("Unknown mapped column")
        return {
            name: state.attrs[name].loaded_value
            for name in names
            if name not in hidden
            and (visible is None or name in visible)
            and (include is None or name in include)
            and state.attrs[name].loaded_value is not NO_VALUE
        }

    def to_json(self, *, include=None):
        """Encode loaded public attributes using explicit JSON-compatible casts."""
        import json
        from datetime import date, datetime, time
        from decimal import Decimal
        from uuid import UUID

        def encode(value):
            if isinstance(value, (date, datetime, time)):
                return value.isoformat()
            if isinstance(value, (Decimal, UUID)):
                return str(value)
            raise TypeError(f"Unsupported JSON attribute type: {type(value).__name__}")

        return json.dumps(self.attributes_to_dict(include=include),
                          default=encode, allow_nan=False, ensure_ascii=False)

    def get_attributes(self):
        """Return loaded mapped attributes for internal model inspection."""
        from sqlalchemy.orm.attributes import NO_VALUE
        state = inspect(self)
        return {attr.key: state.attrs[attr.key].loaded_value
                for attr in state.mapper.column_attrs
                if state.attrs[attr.key].loaded_value is not NO_VALUE}

    @classmethod
    def observe(cls, observer, *, registry, name):
        """Register a trusted synchronous lifecycle observer at bootstrap."""
        from .observer_registry import ObserverRegistry
        if not isinstance(registry, ObserverRegistry):
            raise TypeError("Expected ObserverRegistry")
        registry.register(name, cls, observer)
        return observer

    @classmethod
    def forget_observer(cls, name, *, registry):
        from .observer_registry import ObserverRegistry
        if not isinstance(registry, ObserverRegistry):
            raise TypeError("Expected ObserverRegistry")
        if name not in registry.names_for(cls):
            return False
        return registry.remove(name)

    @classmethod
    def observer_names(cls, *, registry):
        from .observer_registry import ObserverRegistry
        if not isinstance(registry, ObserverRegistry):
            raise TypeError("Expected ObserverRegistry")
        return registry.names_for(cls)

    def attach(self, name, *targets, session=None):
        from .pivot import attach
        return attach(_session(session), self, name, *targets)

    def detach(self, name, *targets, session=None):
        from .pivot import detach
        return detach(_session(session), self, name, *targets)

    def sync(self, name, targets, *, session=None):
        from .pivot import sync
        return sync(_session(session), self, name, targets)

    def toggle(self, name, targets, *, session=None):
        """Toggle the supplied links; preserve all other association rows."""
        from .pivot import toggle
        return toggle(_session(session), self, name, targets)

    def set_pivot_attributes(self, name, target, values, *, allowed, session=None):
        from .pivot import set_attributes
        return set_attributes(_session(session), self, name, target, values,
                              allowed=allowed)

    @classmethod
    def cast_attributes(cls, values):
        """Prepare mapped, fillable inputs using declared synchronous casts."""
        from .orm_attribute_cast_registry import CastRegistry
        from collections.abc import Mapping
        if not isinstance(values, Mapping) or not set(values) <= cls._creation_fields():
            raise ValueError("Unfillable model attributes")
        registry = CastRegistry(getattr(cls, "__casts__", {}))
        if not set(registry.fields()) <= set(inspect(cls).column_attrs.keys()):
            raise ValueError("Unknown cast column")
        return registry.cast(values)

    @classmethod
    def create_casted(cls, *, session=None, **values):
        return cls.create(_session(session), **cls.cast_attributes(values))

    @classmethod
    def make_casted(cls, **values):
        return cls.make(**cls.cast_attributes(values))

    def fill_casted(self, values):
        return self.fill(type(self).cast_attributes(values))

    def update_casted(self, values, *, session=None):
        return self.update(type(self).cast_attributes(values), session=session)

    @classmethod
    def where_greater_than(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_greater_than(cls._query_column(column), value)

    @classmethod
    def where_greater_or_equal(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_greater_or_equal(cls._query_column(column), value)

    @classmethod
    def where_less_than(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_less_than(cls._query_column(column), value)

    @classmethod
    def where_less_or_equal(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_less_or_equal(cls._query_column(column), value)

    @classmethod
    def where_not_equal(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_equal(cls._query_column(column), value)

    @classmethod
    def where_half_open(cls, column, lower, upper, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_half_open(cls._query_column(column), lower, upper)

    @classmethod
    def where_not_between(cls, column, lower, upper, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_between(cls._query_column(column), lower, upper)

    @classmethod
    def where_distinct_from(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_distinct_from(cls._query_column(column), value)

    @classmethod
    def where_not_distinct_from(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_distinct_from(cls._query_column(column), value)

    @classmethod
    def where_modulo(cls, column, divisor, remainder=0, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_modulo(cls._query_column(column), divisor, remainder)

    @classmethod
    def where_null_all(cls, names, *, session=None):
        return cls.query(session).where_null_all(names)

    @classmethod
    def where_null_any(cls, names, *, session=None):
        return cls.query(session).where_null_any(names)

    @classmethod
    def where_not_null_all(cls, names, *, session=None):
        return cls.query(session).where_not_null_all(names)

    @classmethod
    def where_not_null_any(cls, names, *, session=None):
        return cls.query(session).where_not_null_any(names)

    @classmethod
    def where_true(cls, column, *, session=None):
        return cls.query(session).where_true(cls._query_column(column))

    @classmethod
    def where_false(cls, column, *, session=None):
        return cls.query(session).where_false(cls._query_column(column))

    @classmethod
    def where_empty_string(cls, column, *, session=None):
        return cls.query(session).where_empty_string(cls._query_column(column))

    @classmethod
    def where_not_empty_string(cls, column, *, session=None):
        return cls.query(session).where_not_empty_string(cls._query_column(column))

    @classmethod
    def where_length_between(cls, column, minimum, maximum, *, session=None):
        return cls.query(session).where_length_between(cls._query_column(column), minimum, maximum)

    @classmethod
    def where_column(cls, left, comparison, right, *, session=None):
        return cls.query(session).where_column(cls._query_column(left), comparison, cls._query_column(right))

    @classmethod
    def where_like(cls, column, pattern, *, insensitive=False, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_like(cls._query_column(column), pattern, insensitive=insensitive)

    @classmethod
    def where_contains(cls, column, value, *, insensitive=False, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_contains(cls._query_column(column), value, insensitive=insensitive)

    @classmethod
    def where_not_contains(cls, column, value, *, insensitive=False, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_contains(cls._query_column(column), value, insensitive=insensitive)

    @classmethod
    def where_starts_with(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_starts_with(cls._query_column(column), value)

    @classmethod
    def where_ends_with(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_ends_with(cls._query_column(column), value)

    @classmethod
    def where_not_starts_with(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_starts_with(cls._query_column(column), value)

    @classmethod
    def where_not_ends_with(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_not_ends_with(cls._query_column(column), value)

    @classmethod
    def where_lower_equal(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_lower_equal(cls._query_column(column), value)

    @classmethod
    def where_trimmed_equal(cls, column, value, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_trimmed_equal(cls._query_column(column), value)

    @classmethod
    def where_length_equal(cls, column, length, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_length_equal(cls._query_column(column), length)

    @classmethod
    def where_key(cls, identity, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_key(identity)

    @classmethod
    def where_keys(cls, identities, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_keys(identities)

    @classmethod
    def where_key_not(cls, identity, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_key_not(identity)

    @classmethod
    def where_keys_not(cls, identities, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).where_keys_not(identities)

    @classmethod
    def pluck_map(cls, column, key_column, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).pluck_map(cls._query_column(column), cls._query_column(key_column))

    @classmethod
    def pluck_rows(cls, names, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).pluck_rows(names)

    @classmethod
    def pluck_tuples(cls, names, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).pluck_tuples(names)

    @classmethod
    def distinct_rows(cls, names, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).distinct_rows(names)

    @classmethod
    def first_n(cls, count, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).first_n(count)

    @classmethod
    def bounded_get(cls, maximum, *, session=None):
        """Delegate to the scoped query builder."""
        return cls.query(session).bounded_get(maximum)

    @classmethod
    def where_date(cls, column, day, *, session=None):
        return cls.query(session).where_date(cls._query_column(column), day)

    @classmethod
    def where_year(cls, column, year, *, session=None):
        return cls.query(session).where_year(cls._query_column(column), year)

    @classmethod
    def where_month(cls, column, month, *, session=None):
        return cls.query(session).where_month(cls._query_column(column), month)

    @classmethod
    def where_day(cls, column, day, *, session=None):
        return cls.query(session).where_day(cls._query_column(column), day)

    @classmethod
    def where_time(cls, column, value, *, session=None):
        return cls.query(session).where_time(cls._query_column(column), value)

    @classmethod
    def where_any(cls, *expressions, session=None):
        return cls.query(session).where_any(*expressions)

    @classmethod
    def where_all(cls, *expressions, session=None):
        return cls.query(session).where_all(*expressions)

    @classmethod
    def where_none(cls, *expressions, session=None):
        return cls.query(session).where_none(*expressions)

    @classmethod
    def when(cls, condition, callback, otherwise=None, *, session=None):
        return cls.query(session).when(condition, callback, otherwise)

    @classmethod
    def unless(cls, condition, callback, otherwise=None, *, session=None):
        return cls.query(session).unless(condition, callback, otherwise)

    @classmethod
    def aggregate(cls, column, operation, *, session=None):
        return cls.query(session).aggregate(cls._query_column(column), operation)

    @classmethod
    def aggregate_or(cls, column, operation, default, *, session=None):
        return cls.query(session).aggregate_or(cls._query_column(column), operation, default)

    @classmethod
    def count_distinct_rows(cls, names, *, session=None):
        return cls.query(session).count_distinct_rows(names)

    @classmethod
    def group_count(cls, column, *, session=None):
        return cls.query(session).group_count(cls._query_column(column))

    @classmethod
    def group_aggregate(cls, group_column, value_column, operation, *, session=None):
        return cls.query(session).group_aggregate(cls._query_column(group_column), cls._query_column(value_column), operation)

    @classmethod
    def aggregate_many(cls, metrics, *, session=None):
        return cls.query(session).aggregate_many(metrics)

    @classmethod
    def column_span(cls, column, *, session=None):
        return cls.query(session).column_span(cls._query_column(column))

    @classmethod
    def value_or_fail(cls, column, *, session=None):
        return cls.query(session).value_or_fail(cls._query_column(column))

    @classmethod
    def sole_value(cls, column, *, session=None):
        return cls.query(session).sole_value(cls._query_column(column))

    @classmethod
    def first_or_fail(cls, *, session=None):
        return cls.query(session).first_or_fail()

    @classmethod
    def json_string(cls, name, path, value, *, session=None):
        from .query_json import json_string
        return json_string(cls.query(session), name, path, value)

    @classmethod
    def json_integer(cls, name, path, value, *, session=None):
        from .query_json import json_integer
        return json_integer(cls.query(session), name, path, value)

    @classmethod
    def json_boolean(cls, name, path, value, *, session=None):
        from .query_json import json_boolean
        return json_boolean(cls.query(session), name, path, value)

    @classmethod
    def json_number(cls, name, path, value, *, session=None):
        from .query_json import json_number
        return json_number(cls.query(session), name, path, value)

    @classmethod
    def json_string_in(cls, name, path, values, *, session=None):
        from .query_json import json_string_in
        return json_string_in(cls.query(session), name, path, values)

    @classmethod
    def json_integer_between(cls, name, path, lower, upper, *, session=None):
        from .query_json import json_integer_between
        return json_integer_between(cls.query(session), name, path, lower, upper)

    @classmethod
    def json_string_like(cls, name, path, pattern, *, session=None):
        from .query_json import json_string_like
        return json_string_like(cls.query(session), name, path, pattern)

    @classmethod
    def json_order_string(cls, name, path, *, descending=False, session=None):
        from .query_json import json_order_string
        return json_order_string(cls.query(session), name, path, descending=descending)

    @classmethod
    def json_order_integer(cls, name, path, *, descending=False, session=None):
        from .query_json import json_order_integer
        return json_order_integer(cls.query(session), name, path, descending=descending)

    @classmethod
    def json_pluck_string(cls, name, path, *, session=None):
        from .query_json import json_pluck_string
        return json_pluck_string(cls.query(session), name, path)

    @classmethod
    def json_pluck_integer(cls, name, path, *, session=None):
        from .query_json import json_pluck_integer
        return json_pluck_integer(cls.query(session), name, path)

    @classmethod
    def json_sql_null(cls, name, *, session=None):
        from .query_json import json_sql_null
        return json_sql_null(cls.query(session), name)

    @classmethod
    def json_integer_gt(cls, name, path, value, *, session=None):
        from .query_json import json_integer_gt
        return json_integer_gt(cls.query(session), name, path, value)

    @classmethod
    def json_integer_lt(cls, name, path, value, *, session=None):
        from .query_json import json_integer_lt
        return json_integer_lt(cls.query(session), name, path, value)

    @classmethod
    def json_number_between(cls, name, path, lower, upper, *, session=None):
        from .query_json import json_number_between
        return json_number_between(cls.query(session), name, path, lower, upper)

    @classmethod
    def json_string_starts_with(cls, name, path, value, *, session=None):
        from .query_json import json_string_starts_with
        return json_string_starts_with(cls.query(session), name, path, value)

    @classmethod
    def json_string_ends_with(cls, name, path, value, *, session=None):
        from .query_json import json_string_ends_with
        return json_string_ends_with(cls.query(session), name, path, value)

    @classmethod
    def json_string_contains(cls, name, path, value, *, session=None):
        from .query_json import json_string_contains
        return json_string_contains(cls.query(session), name, path, value)

    @classmethod
    def json_integer_in(cls, name, path, values, *, session=None):
        from .query_json import json_integer_in
        return json_integer_in(cls.query(session), name, path, values)

    @classmethod
    def json_order_number(cls, name, path, *, descending=False, session=None):
        from .query_json import json_order_number
        return json_order_number(cls.query(session), name, path, descending=descending)

    @classmethod
    def json_pluck_number(cls, name, path, *, session=None):
        from .query_json import json_pluck_number
        return json_pluck_number(cls.query(session), name, path)

    @classmethod
    def json_pluck_boolean(cls, name, path, *, session=None):
        from .query_json import json_pluck_boolean
        return json_pluck_boolean(cls.query(session), name, path)

    @classmethod
    def json_integer_gte(cls, name, path, value, *, session=None):
        from .query_json import json_integer_gte
        return json_integer_gte(cls.query(session), name, path, value)

    @classmethod
    def json_integer_lte(cls, name, path, value, *, session=None):
        from .query_json import json_integer_lte
        return json_integer_lte(cls.query(session), name, path, value)

    @classmethod
    def json_number_gt(cls, name, path, value, *, session=None):
        from .query_json import json_number_gt
        return json_number_gt(cls.query(session), name, path, value)

    @classmethod
    def json_number_lt(cls, name, path, value, *, session=None):
        from .query_json import json_number_lt
        return json_number_lt(cls.query(session), name, path, value)

    @classmethod
    def json_string_not_equal(cls, name, path, value, *, session=None):
        from .query_json import json_string_not_equal
        return json_string_not_equal(cls.query(session), name, path, value)

    @classmethod
    def json_integer_not_in(cls, name, path, values, *, session=None):
        from .query_json import json_integer_not_in
        return json_integer_not_in(cls.query(session), name, path, values)

    @classmethod
    def json_boolean_not_equal(cls, name, path, value, *, session=None):
        from .query_json import json_boolean_not_equal
        return json_boolean_not_equal(cls.query(session), name, path, value)

    @classmethod
    def json_string_null(cls, name, path, *, session=None):
        from .query_json import json_string_null
        return json_string_null(cls.query(session), name, path)

    @classmethod
    def json_string_not_null(cls, name, path, *, session=None):
        from .query_json import json_string_not_null
        return json_string_not_null(cls.query(session), name, path)

    @classmethod
    def project(cls, *names, session=None):
        from .query_projections import project
        return project(cls.query(session), *names)

    @classmethod
    def pairs(cls, key, value, *, session=None):
        from .query_projections import pairs
        return pairs(cls.query(session), key, value)

    @classmethod
    def keyed_values(cls, key, value, *, session=None):
        from .query_projections import keyed_values
        return keyed_values(cls.query(session), key, value)

    @classmethod
    def grouped_count(cls, name, *, session=None):
        from .query_projections import grouped_count
        return grouped_count(cls.query(session), name)

    @classmethod
    def grouped_sum(cls, key, value, *, session=None):
        from .query_projections import grouped_sum
        return grouped_sum(cls.query(session), key, value)

    @classmethod
    def grouped_avg(cls, key, value, *, session=None):
        from .query_projections import grouped_avg
        return grouped_avg(cls.query(session), key, value)

    @classmethod
    def grouped_min(cls, key, value, *, session=None):
        from .query_projections import grouped_min
        return grouped_min(cls.query(session), key, value)

    @classmethod
    def grouped_max(cls, key, value, *, session=None):
        from .query_projections import grouped_max
        return grouped_max(cls.query(session), key, value)

    @classmethod
    def distinct_count(cls, name, *, session=None):
        from .query_projections import distinct_count
        return distinct_count(cls.query(session), name)

    @classmethod
    def null_count(cls, name, *, session=None):
        from .query_projections import null_count
        return null_count(cls.query(session), name)

    @classmethod
    def nonnull_count(cls, name, *, session=None):
        from .query_projections import nonnull_count
        return nonnull_count(cls.query(session), name)

    @classmethod
    def column_range(cls, name, *, session=None):
        from .query_projections import column_range
        return column_range(cls.query(session), name)

    @classmethod
    def project_bounded(cls, *names, maximum=1000, session=None):
        from .query_projections import project_bounded
        return project_bounded(cls.query(session), *names, maximum=maximum)

    @classmethod
    def project_first(cls, *names, session=None):
        from .query_projections import project_first
        return project_first(cls.query(session), *names)

    @classmethod
    def project_sole(cls, *names, session=None):
        from .query_projections import project_sole
        return project_sole(cls.query(session), *names)

    @classmethod
    def project_index(cls, key, *names, maximum=1000, session=None):
        from .query_projections import project_index
        return project_index(cls.query(session), key, *names, maximum=maximum)

    @classmethod
    def project_column_values(cls, name, *, maximum=1000, session=None):
        from .query_projections import project_column_values
        return project_column_values(cls.query(session), name, maximum=maximum)

    @classmethod
    def project_unique_values(cls, name, *, maximum=1000, session=None):
        from .query_projections import project_unique_values
        return project_unique_values(cls.query(session), name, maximum=maximum)

    @classmethod
    def grouped_summary(cls, key, value, *, maximum=1000, session=None):
        from .query_projections import grouped_summary
        return grouped_summary(cls.query(session), key, value, maximum=maximum)

    @classmethod
    def projection_null_report(cls, *names, session=None):
        from .query_projections import projection_null_report
        return projection_null_report(cls.query(session), *names)

    @classmethod
    def project_map(cls, names, callback, *, maximum=1000, session=None):
        from .query_projections import project_map
        return project_map(cls.query(session), names, callback, maximum=maximum)

    @classmethod
    def for_update(cls, *, session=None):
        from .query_locking import for_update
        return for_update(cls.query(session))

    @classmethod
    def nowait(cls, *, session=None):
        from .query_locking import nowait
        return nowait(cls.query(session))

    @classmethod
    def skip_locked(cls, *, session=None):
        from .query_locking import skip_locked
        return skip_locked(cls.query(session))

    @classmethod
    def shared_lock(cls, *, session=None):
        from .query_locking import shared_lock
        return shared_lock(cls.query(session))

    @classmethod
    def shared_nowait(cls, *, session=None):
        from .query_locking import shared_nowait
        return shared_nowait(cls.query(session))

    @classmethod
    def shared_skip_locked(cls, *, session=None):
        from .query_locking import shared_skip_locked
        return shared_skip_locked(cls.query(session))

    @classmethod
    def key_share(cls, *, session=None):
        from .query_locking import key_share
        return key_share(cls.query(session))

    @classmethod
    def no_key_update(cls, *, session=None):
        from .query_locking import no_key_update
        return no_key_update(cls.query(session))

    @classmethod
    def lock_model(cls, *, session=None):
        from .query_locking import lock_model
        return lock_model(cls.query(session))

    @classmethod
    def lock_model_nowait(cls, *, session=None):
        from .query_locking import lock_model_nowait
        return lock_model_nowait(cls.query(session))

    @classmethod
    def lock_first(cls, *, session=None):
        from .query_locking import lock_first
        return lock_first(cls.query(session))

    @classmethod
    def lock_many(cls, *, limit=100, session=None):
        from .query_locking import lock_many
        return lock_many(cls.query(session), limit=limit)

    @classmethod
    def lock_dialect(cls, *, session=None):
        from .query_locking import lock_dialect
        return lock_dialect(cls.query(session))

    @classmethod
    def lock_require_transaction(cls, *, session=None):
        from .query_locking import lock_require_transaction
        return lock_require_transaction(cls.query(session))

    @classmethod
    def lock_with_policy(cls, *, session=None, **options):
        from .query_locking import lock_with_policy
        return lock_with_policy(cls.query(session), **options)

    @classmethod
    def lock_selected_keys(cls, identities, *, session=None, **options):
        from .query_locking import lock_selected_keys
        return lock_selected_keys(cls.query(session), identities, **options)

    @classmethod
    def lock_first_checked(cls, *, session=None, **options):
        from .query_locking import lock_first_checked
        return lock_first_checked(cls.query(session), **options)

    @classmethod
    def lock_bounded_rows(cls, *, limit=100, session=None, **options):
        from .query_locking import lock_bounded_rows
        return lock_bounded_rows(cls.query(session), limit=limit, **options)

    @classmethod
    def lock_exact_count(cls, expected, *, session=None, **options):
        from .query_locking import lock_exact_count
        return lock_exact_count(cls.query(session), expected, **options)

    @classmethod
    def lock_apply(cls, callback, *, limit=100, session=None, **options):
        from .query_locking import lock_apply
        return lock_apply(cls.query(session), callback, limit=limit, **options)

    @classmethod
    def lock_identity_order(cls, *, session=None):
        from .query_locking import lock_identity_order
        return lock_identity_order(cls.query(session))

    @classmethod
    def stream(cls, *, batch_size=100, max_rows=None, cancelled=None, session=None):
        from .orm_query_streaming import stream
        return stream(cls.query(session), batch_size=batch_size, max_rows=max_rows, cancelled=cancelled)

    @classmethod
    def stream_batches(cls, *, batch_size=100, session=None, **options):
        from .orm_query_streaming import stream_batches
        return stream_batches(cls.query(session), batch_size=batch_size, **options)

    @classmethod
    def stream_map(cls, transform, *, session=None, **options):
        from .orm_query_streaming import stream_map
        return stream_map(cls.query(session), transform, **options)

    @classmethod
    def stream_filter(cls, predicate, *, session=None, **options):
        from .orm_query_streaming import stream_filter
        return stream_filter(cls.query(session), predicate, **options)

    @classmethod
    def stream_reduce(cls, reducer, initial, *, session=None, **options):
        from .orm_query_streaming import stream_reduce
        return stream_reduce(cls.query(session), reducer, initial, **options)

    @classmethod
    def stream_take_while(cls, predicate, *, session=None, **options):
        from .orm_query_streaming import stream_take_while
        return stream_take_while(cls.query(session), predicate, **options)

    @classmethod
    def stream_first_match(cls, predicate, *, session=None, **options):
        from .orm_query_streaming import stream_first_match
        return stream_first_match(cls.query(session), predicate, **options)

    @classmethod
    def stream_every(cls, predicate, *, session=None, **options):
        from .orm_query_streaming import stream_every
        return stream_every(cls.query(session), predicate, **options)

    @classmethod
    def stream_count(cls, *, session=None, **options):
        from .orm_query_streaming import stream_count
        return stream_count(cls.query(session), **options)

    @classmethod
    def stream_process_batches(cls, callback, *, batch_size=100, session=None, **options):
        from .orm_query_streaming import stream_process_batches
        return stream_process_batches(cls.query(session), callback, batch_size=batch_size, **options)

    @classmethod
    def stream_authorized(cls, *, actor, authorize, session=None, **options):
        from .orm_query_streaming import stream_authorized
        return stream_authorized(cls.query(session), actor=actor, authorize=authorize, **options)

    @classmethod
    def compose(cls, *transforms, observe=None, session=None):
        from .orm_query_tap import compose
        return compose(cls.query(session), *transforms, observe=observe)

    @classmethod
    def query_predicates(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_predicates
        return query_predicates(cls.query(session), registry, selection)

    @classmethod
    def query_where_registry(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_where_registry
        return query_where_registry(cls.query(session), registry, selection)

    @classmethod
    def query_where_registry_any(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_where_registry_any
        return query_where_registry_any(cls.query(session), registry, selection)

    @classmethod
    def query_where_registry_none(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_where_registry_none
        return query_where_registry_none(cls.query(session), registry, selection)

    @classmethod
    def query_where_registry_authorized(cls, registry, selection, *, actor, authorize, session=None):
        from .orm_query_tap import query_where_registry_authorized
        return query_where_registry_authorized(cls.query(session), registry, selection, actor=actor, authorize=authorize)

    @classmethod
    def query_where_registry_optional(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_where_registry_optional
        return query_where_registry_optional(cls.query(session), registry, selection)

    @classmethod
    def query_registry_compose(cls, registry, groups, *, session=None):
        from .orm_query_tap import query_registry_compose
        return query_registry_compose(cls.query(session), registry, groups)

    @classmethod
    def query_registry_report(cls, registry, selection, *, session=None):
        from .orm_query_tap import query_registry_report
        return query_registry_report(cls.query(session), registry, selection)

    @classmethod
    def explain(cls, *, max_rows=1000, details_only=False, session=None):
        from .orm_query_explain_sqlite import explain
        return explain(cls.query(session), max_rows=max_rows, details_only=details_only)

    @classmethod
    def ranked_records(cls, *, fields, order_by, partition_by=(), descending=False, max_rows=1000, dense=False, session=None):
        from .orm_query_window_ranking import ranked_records
        return ranked_records(cls.query(session), fields=fields, order_by=order_by, partition_by=partition_by, descending=descending, max_rows=max_rows, dense=dense)

    @classmethod
    def window_fields(cls, fields, order_by, partition_by, *, session=None):
        from .orm_query_window_ranking import window_fields
        return window_fields(cls.query(session), fields, order_by, partition_by)

    @classmethod
    def window_base(cls, fields, order_by, partition_by, *, session=None):
        from .orm_query_window_ranking import window_base
        return window_base(cls.query(session), fields, order_by, partition_by)

    @classmethod
    def window_statement(cls, *, fields, order_by, partition_by=(), kind='row_number', descending=False, value_field=None, session=None):
        from .orm_query_window_ranking import window_statement
        return window_statement(cls.query(session), fields=fields, order_by=order_by, partition_by=partition_by, kind=kind, descending=descending, value_field=value_field)

    @classmethod
    def window_records(cls, *, max_rows=1000, session=None, **options):
        from .orm_query_window_ranking import window_records
        return window_records(cls.query(session), max_rows=max_rows, **options)

    @classmethod
    def window_row_numbers(cls, *, session=None, **options):
        from .orm_query_window_ranking import window_row_numbers
        return window_row_numbers(cls.query(session), **options)

    @classmethod
    def window_running_totals(cls, *, value_field, session=None, **options):
        from .orm_query_window_ranking import window_running_totals
        return window_running_totals(cls.query(session), value_field=value_field, **options)

    @classmethod
    def window_running_counts(cls, *, session=None, **options):
        from .orm_query_window_ranking import window_running_counts
        return window_running_counts(cls.query(session), **options)

    @classmethod
    def window_lag(cls, *, value_field, session=None, **options):
        from .orm_query_window_ranking import window_lag
        return window_lag(cls.query(session), value_field=value_field, **options)

    @classmethod
    def window_lead(cls, *, value_field, session=None, **options):
        from .orm_query_window_ranking import window_lead
        return window_lead(cls.query(session), value_field=value_field, **options)

    @classmethod
    def window_moving_sum(cls, *, fields, order_by, value_field, preceding=2, partition_by=(), descending=False, max_rows=1000, session=None):
        """Compute bounded moving sums within the selected model scope."""
        from .orm_query_window_ranking import window_records
        return window_records(cls.query(session), fields=fields, order_by=order_by, partition_by=partition_by, kind="moving_sum", value_field=value_field, preceding=preceding, descending=descending, max_rows=max_rows)

    @classmethod
    def window_moving_average(cls, *, fields, order_by, value_field, preceding=2, partition_by=(), descending=False, max_rows=1000, session=None):
        """Compute bounded moving averages within the selected model scope."""
        from .orm_query_window_ranking import window_records
        return window_records(cls.query(session), fields=fields, order_by=order_by, partition_by=partition_by, kind="moving_avg", value_field=value_field, preceding=preceding, descending=descending, max_rows=max_rows)

    @classmethod
    def window_top_n(cls, *, n, max_rows=1000, session=None, **options):
        from .orm_query_window_ranking import window_top_n
        return window_top_n(cls.query(session), n=n, max_rows=max_rows, **options)

    @classmethod
    def ranking_statement(cls, fields, order, partitions=(), *, descending=False, kind='row_number', session=None):
        from .orm_query_window_ranking import ranking_statement
        return ranking_statement(cls.query(session), fields, order, partitions, descending=descending, kind=kind)

    @classmethod
    def ranking_top_statement(cls, fields, order, partitions=(), *, top=1, session=None, **options):
        from .orm_query_window_ranking import ranking_top_statement
        return ranking_top_statement(cls.query(session), fields, order, partitions, top=top, **options)

    @classmethod
    def ranking_top_records(cls, fields, order, partitions=(), *, top=1, maximum=1000, session=None, **options):
        from .orm_query_window_ranking import ranking_top_records
        return ranking_top_records(cls.query(session), fields, order, partitions, top=top, maximum=maximum, **options)

    @classmethod
    def ranking_authorized(cls, fields, order, partitions=(), *, actor, authorize, session=None, **options):
        from .orm_query_window_ranking import ranking_authorized
        return ranking_authorized(cls.query(session), fields, order, partitions, actor=actor, authorize=authorize, **options)

    @classmethod
    def ranking_top_report(cls, fields, order, partitions=(), *, session=None, **options):
        from .orm_query_window_ranking import ranking_top_report
        return ranking_top_report(cls.query(session), fields, order, partitions, **options)

    @classmethod
    def scalar_subquery(cls, field, *, single_row=False, correlate=None, session=None):
        from .orm_query_scalar_subquery import scalar_subquery
        return scalar_subquery(cls.query(session), field, single_row=single_row, correlate=correlate)

    @classmethod
    def scalar_visible_fields(cls, *, session=None):
        from .orm_query_scalar_subquery import scalar_visible_fields
        return scalar_visible_fields(cls.query(session))

    @classmethod
    def scalar_checked(cls, field, *, session=None, **options):
        from .orm_query_scalar_subquery import scalar_checked
        return scalar_checked(cls.query(session), field, **options)

    @classmethod
    def scalar_value(cls, field, *, session=None, **options):
        from .orm_query_scalar_subquery import scalar_value
        return scalar_value(cls.query(session), field, **options)

    @classmethod
    def scalar_default(cls, field, default, *, session=None, **options):
        from .orm_query_scalar_subquery import scalar_default
        return scalar_default(cls.query(session), field, default, **options)

    @classmethod
    def scalar_compare(cls, field, operator, value, *, session=None, **options):
        from .orm_query_scalar_subquery import scalar_compare
        return scalar_compare(cls.query(session), field, operator, value, **options)

    @classmethod
    def scalar_is_null(cls, field, *, session=None, **options):
        from .orm_query_scalar_subquery import scalar_is_null
        return scalar_is_null(cls.query(session), field, **options)

    @classmethod
    def scalar_authorized(cls, field, *, actor, authorize, session=None, **options):
        from .orm_query_scalar_subquery import scalar_authorized
        return scalar_authorized(cls.query(session), field, actor=actor, authorize=authorize, **options)

    @classmethod
    def scalar_aggregate(cls, field, operation, *, session=None):
        from .orm_query_scalar_subquery import scalar_aggregate
        return scalar_aggregate(cls.query(session), field, operation)

    @classmethod
    def scalar_require_one(cls, field, *, session=None):
        from .orm_query_scalar_subquery import scalar_require_one
        return scalar_require_one(cls.query(session), field)

    @classmethod
    def savepoint(cls, *, session=None):
        from .orm_query_savepoint import savepoint
        return savepoint(_session(session))

    @classmethod
    def savepoint_checked(cls, operation, *, session=None):
        from .orm_query_savepoint import savepoint_checked
        return savepoint_checked(_session(session), operation)

    @classmethod
    def savepoint_attempt(cls, operation, *, recover=(), session=None):
        from .orm_query_savepoint import savepoint_attempt
        return savepoint_attempt(_session(session), operation, recover=recover)

    @classmethod
    def savepoint_batch(cls, operations, *, maximum=100, recover=(), session=None):
        from .orm_query_savepoint import savepoint_batch
        return savepoint_batch(_session(session), operations, maximum=maximum, recover=recover)

    @classmethod
    def savepoint_retry_failed(cls, operations, results, *, maximum=100, recover=(), session=None):
        from .orm_query_savepoint import savepoint_retry_failed
        return savepoint_retry_failed(_session(session), operations, results, maximum=maximum, recover=recover)

    @classmethod
    def savepoint_authorized_batch(cls, operations, *, actor, authorize, maximum=100, recover=(), session=None):
        from .orm_query_savepoint import savepoint_authorized_batch
        return savepoint_authorized_batch(_session(session), operations, actor=actor, authorize=authorize, maximum=maximum, recover=recover)

    @classmethod
    def optimistic_version(cls, identity, *, version_field='version', session=None):
        from .orm_optimistic_update import optimistic_version
        return optimistic_version(_session(session), cls, identity, version_field=version_field)

    @classmethod
    def optimistic_matches(cls, identity, expected_version, *, session=None, **options):
        from .orm_optimistic_update import optimistic_matches
        return optimistic_matches(_session(session), cls, identity, expected_version, **options)

    @classmethod
    def optimistic_require_version(cls, identity, expected_version, *, session=None, **options):
        from .orm_optimistic_update import optimistic_require_version
        return optimistic_require_version(_session(session), cls, identity, expected_version, **options)

    def identity(self):
        from .model_lifecycle import identity
        return identity(self)

    def is_persistent(self):
        from .model_lifecycle import is_persistent
        return is_persistent(self)

    def is_pending(self):
        from .model_lifecycle import is_pending
        return is_pending(self)

    def is_transient(self):
        from .model_lifecycle import is_transient
        return is_transient(self)

    def is_detached(self):
        from .model_lifecycle import is_detached
        return is_detached(self)

    def is_deleted(self):
        from .model_lifecycle import is_deleted
        return is_deleted(self)

    def changed_fields(self):
        from .model_lifecycle import changed_fields
        return changed_fields(self)

    def field_history(self, name):
        from .model_lifecycle import field_history
        return field_history(self, name)

    def loaded_fields(self):
        from .model_lifecycle import loaded_fields
        return loaded_fields(self)

    def unloaded_fields(self):
        from .model_lifecycle import unloaded_fields
        return unloaded_fields(self)

    def loaded_snapshot(self, names):
        from .model_lifecycle import loaded_snapshot
        return loaded_snapshot(self, names)

    def selected_history(self, names):
        from .model_lifecycle import selected_history
        return selected_history(self, names)

    def loaded_field_changes(self, names):
        from .model_lifecycle import loaded_field_changes
        return loaded_field_changes(self, names)

    def require_loaded_fields(self, names):
        from .model_lifecycle import require_loaded_fields
        return require_loaded_fields(self, names)

    def compare_loaded_snapshot(self, expected):
        from .model_lifecycle import compare_loaded_snapshot
        return compare_loaded_snapshot(self, expected)

    def persistent_identity_dict(self):
        from .model_lifecycle import persistent_identity_dict
        return persistent_identity_dict(self)

    def lifecycle_state(self):
        from .model_lifecycle import lifecycle_state
        return lifecycle_state(self)

    def persistent_identity(self, *, allow_detached=False):
        from .orm_model_persistent_identity import persistent_identity
        return persistent_identity(self, allow_detached=allow_detached)

    def same_identity(self, right, *, allow_detached=False, same_session=False):
        from .orm_model_persistent_identity import same_identity
        return same_identity(self, right, allow_detached=allow_detached, same_session=same_session)

    def identity_columns(self):
        from .orm_model_persistent_identity import identity_columns
        return identity_columns(self)

    def identity_mapping(self, *, allow_detached=False):
        from .orm_model_persistent_identity import identity_mapping
        return identity_mapping(self, allow_detached=allow_detached)

    def identity_model(self, *, allow_detached=False):
        from .orm_model_persistent_identity import identity_model
        return identity_model(self, allow_detached=allow_detached)

    def identity_matches_mapping(self, expected, *, allow_detached=False):
        from .orm_model_persistent_identity import identity_matches_mapping
        return identity_matches_mapping(self, expected, allow_detached=allow_detached)

    @classmethod
    def model_column_contract(cls):
        from .orm_model_column_validation import model_column_contract
        return model_column_contract(cls)

    @classmethod
    def model_writable_fields(cls):
        from .orm_model_column_validation import model_writable_fields
        return model_writable_fields(cls)

    @classmethod
    def model_validate_writable(cls, values, *, required=()):
        from .orm_model_column_validation import model_validate_writable
        return model_validate_writable(cls, values, required=required)

    @classmethod
    def validate_attributes(cls, values, *, allowed, required=(), validators=None):
        from .orm_model_column_validation import validate_attributes
        return validate_attributes(cls, values, allowed=allowed, required=required, validators=validators)

    @classmethod
    def model_require_field_types(cls, values, *, allowed, required=()):
        from .orm_model_column_validation import model_require_field_types
        return model_require_field_types(cls, values, allowed=allowed, required=required)

    @classmethod
    def model_validation_errors(cls, values, *, allowed, required=()):
        from .orm_model_column_validation import model_validation_errors
        return model_validation_errors(cls, values, allowed=allowed, required=required)

    @classmethod
    def model_validate_batch(cls, rows, *, allowed, required=(), maximum=100):
        from .orm_model_column_validation import model_validate_batch
        return model_validate_batch(cls, rows, allowed=allowed, required=required, maximum=maximum)

    @classmethod
    def model_validate_defaults(cls, values, defaults, *, allowed, required=()):
        from .orm_model_column_validation import model_validate_defaults
        return model_validate_defaults(cls, values, defaults, allowed=allowed, required=required)

    @classmethod
    def model_validate_transform(cls, values, transforms, *, allowed, required=()):
        from .orm_model_column_validation import model_validate_transform
        return model_validate_transform(cls, values, transforms, allowed=allowed, required=required)

    @classmethod
    def model_validate_authorized(cls, values, *, actor, authorize, allowed, required=()):
        from .orm_model_column_validation import model_validate_authorized
        return model_validate_authorized(cls, values, actor=actor, authorize=authorize, allowed=allowed, required=required)

    @classmethod
    def model_validation_report(cls, values, *, allowed, required=()):
        from .orm_model_column_validation import model_validation_report
        return model_validation_report(cls, values, allowed=allowed, required=required)

    @classmethod
    def where_doesnt_have(cls, name, *criteria, include_deleted=False, session=None):
        return cls.query(session).where_doesnt_have(name, *criteria, include_deleted=include_deleted)

    @classmethod
    def with_scoped_related(cls, name, *criteria, include_deleted=False, session=None):
        return cls.query(session).with_scoped_related(name, *criteria, include_deleted=include_deleted)

    @classmethod
    def with_where_has(cls, name, *criteria, include_deleted=False, session=None):
        return cls.query(session).with_where_has(name,*criteria,include_deleted=include_deleted)

    @classmethod
    def where_related_count(cls, name, comparison, count, *, predicate=None, include_deleted=False, session=None):
        return cls.query(session).where_related_count(name, comparison, count, predicate=predicate, include_deleted=include_deleted)

    @classmethod
    def relation_stats(cls, *, session=None, **stats):
        return cls.query(session).relation_stats(**stats)

    @classmethod
    def limit(cls, n, *, session=None):
        return cls.query(session).limit(n)

    @classmethod
    def offset(cls, amount, *, session=None):
        return cls.query(session).offset(amount)

    @classmethod
    def reorder(cls, column, *, descending=False, session=None):
        return cls.query(session).reorder(column, descending=descending)

    @classmethod
    def reorder_many(cls, ordering, *, session=None):
        return cls.query(session).reorder_many(ordering)

    @classmethod
    def order_by_nulls(cls, name, *, descending=False, nulls_first=False, session=None):
        return cls.query(session).order_by_nulls(name, descending=descending, nulls_first=nulls_first)

    @classmethod
    def chunks(cls, size=100, *, session=None):
        return cls.query(session).chunks(size)

    @classmethod
    def lazy(cls, size=100, *, session=None):
        return cls.query(session).lazy(size)

    @classmethod
    def scope(cls, name, *args, session=None, **kwargs):
        return cls.query(session).scope(name, *args, **kwargs)

    @classmethod
    def filter(cls, *expressions, session=None):
        return cls.query(session).filter(*expressions)

    @classmethod
    def export_pages(cls, *, size=100, max_pages=100, after=None, descending=False, session=None):
        from .orm_scoped_keyset_export import export_pages
        return export_pages(cls.query(session), size=size, max_pages=max_pages, after=after, descending=descending)

    @classmethod
    def export_field_policy(cls, fields, *, session=None):
        from .orm_scoped_keyset_export import export_field_policy
        return export_field_policy(cls.query(session), fields)

    @classmethod
    def export_projection(cls, record, fields, *, session=None):
        from .orm_scoped_keyset_export import export_projection
        return export_projection(cls.query(session), record, fields)

    @classmethod
    def export_projected_pages(cls, fields, *, session=None, **options):
        from .orm_scoped_keyset_export import export_projected_pages
        return export_projected_pages(cls.query(session), fields, **options)

    @classmethod
    def export_projected_rows(cls, fields, *, session=None, **options):
        from .orm_scoped_keyset_export import export_projected_rows
        return export_projected_rows(cls.query(session), fields, **options)

    @classmethod
    def export_csv_lines(cls, fields, *, session=None, **options):
        from .orm_scoped_keyset_export import export_csv_lines
        return export_csv_lines(cls.query(session), fields, **options)

    @classmethod
    def export_json_lines(cls, fields, *, session=None, **options):
        from .orm_scoped_keyset_export import export_json_lines
        return export_json_lines(cls.query(session), fields, **options)

    @classmethod
    def export_authorized_rows(cls, fields, *, actor, authorize, session=None, **options):
        from .orm_scoped_keyset_export import export_authorized_rows
        return export_authorized_rows(cls.query(session), fields, actor=actor, authorize=authorize, **options)

    @classmethod
    def export_stream_response(cls, fields, *, format='csv', actor, authorize, maximum=10485760, session=None, **options):
        from .orm_scoped_keyset_export import export_stream_response
        return export_stream_response(cls.query(session), fields, format=format, actor=actor, authorize=authorize, maximum=maximum, **options)

    def patchable_columns(self):
        from .orm_explicit_column_updates import patchable_columns
        return patchable_columns(self)

    def patch_contract(self, allowed, *, nullable=(), immutable=()):
        from .orm_explicit_column_updates import patch_contract
        return patch_contract(self, allowed, nullable=nullable, immutable=immutable)

    def prepare_patch(self, values, *, allowed, nullable=(), immutable=()):
        from .orm_explicit_column_updates import prepare_patch
        return prepare_patch(self, values, allowed=allowed, nullable=nullable, immutable=immutable)

    def patch_changes(self, values, **policy):
        from .orm_explicit_column_updates import patch_changes
        return patch_changes(self, values, **policy)

    def patch_require_original(self, expected):
        from .orm_explicit_column_updates import patch_require_original
        return patch_require_original(self, expected)

    @classmethod
    def search_model_filter(cls, fields, term, *, session=None, **options):
        from .orm_query_literal_search import search_model_columns, search_expression
        query = cls.query(session)
        columns = search_model_columns(cls, fields)
        return query.filter(search_expression(tuple(columns.values()), term, **options))

    @classmethod
    def search_model_clauses(cls, clauses, *, session=None, **options):
        from .orm_query_literal_search import search_model_clauses
        return search_model_clauses(cls.query(session), clauses, **options)

    @classmethod
    def search_clause_authorized(cls, clauses, *, actor, authorize, session=None, **options):
        from .orm_query_literal_search import search_clause_authorized
        return search_clause_authorized(cls.query(session), clauses, actor=actor, authorize=authorize, **options)

    @classmethod
    def null_model_filters(cls, filters, *, session=None):
        from .orm_query_null_policy import null_model_filters
        return null_model_filters(cls.query(session), filters)

    @classmethod
    def require_record(cls, identity, *, session=None):
        from .orm_scoped_existence_contract import require_record
        return require_record(cls.query(session), identity)

    @classmethod
    def scope_identity(cls, identity, *, session=None):
        from .orm_scoped_existence_contract import scope_identity
        return scope_identity(cls.query(session), identity)

    @classmethod
    def scope_identity_set(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_identity_set
        return scope_identity_set(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_key_select(cls, *, session=None):
        from .orm_scoped_existence_contract import scope_key_select
        return scope_key_select(cls.query(session))

    @classmethod
    def scope_lookup_many(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_lookup_many
        return scope_lookup_many(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_find_ordered(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_find_ordered
        return scope_find_ordered(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_require_many(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_require_many
        return scope_require_many(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_missing(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_missing
        return scope_missing(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_contains_all(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_contains_all
        return scope_contains_all(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_contains_any(cls, identities, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_contains_any
        return scope_contains_any(cls.query(session), identities, limit=limit)

    @classmethod
    def scope_project_many(cls, identities, fields, *, limit=500, session=None):
        from .orm_scoped_existence_contract import scope_project_many
        return scope_project_many(cls.query(session), identities, fields, limit=limit)

    @classmethod
    def summarize(cls, column, *, include_average=False, include_null_count=False, session=None):
        from .orm_scoped_aggregate_summary import summarize
        return summarize(cls.query(session), column, include_average=include_average, include_null_count=include_null_count)

    @classmethod
    def summary_columns(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summary_columns
        return summary_columns(cls.query(session), columns)

    @classmethod
    def summary_statement(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summary_statement
        return summary_statement(cls.query(session), columns)

    @classmethod
    def summarize_columns(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summarize_columns
        return summarize_columns(cls.query(session), columns)

    @classmethod
    def summarize_null_ratios(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summarize_null_ratios
        return summarize_null_ratios(cls.query(session), columns)

    @classmethod
    def summarize_non_null_coverage(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summarize_non_null_coverage
        return summarize_non_null_coverage(cls.query(session), columns)

    @classmethod
    def summarize_sum_defaults(cls, columns, *, default=0, session=None):
        from .orm_scoped_aggregate_summary import summarize_sum_defaults
        return summarize_sum_defaults(cls.query(session), columns, default=default)

    @classmethod
    def summarize_ranges(cls, columns, *, session=None):
        from .orm_scoped_aggregate_summary import summarize_ranges
        return summarize_ranges(cls.query(session), columns)

    @classmethod
    def summarize_require_coverage(cls, minimums, *, session=None):
        from .orm_scoped_aggregate_summary import summarize_require_coverage
        return summarize_require_coverage(cls.query(session), minimums)

    @classmethod
    def summarize_authorized(cls, columns, *, actor, authorize, session=None):
        from .orm_scoped_aggregate_summary import summarize_authorized
        return summarize_authorized(cls.query(session), columns, actor=actor, authorize=authorize)

    @classmethod
    def distinct_counts(cls, fields, *, include_null=False, session=None):
        from .orm_scoped_distinct_counts_by_field import distinct_counts
        return distinct_counts(cls.query(session), fields, include_null=include_null)

    @classmethod
    def group_fields(cls, fields, *, session=None):
        from .orm_scoped_grouped_aggregation import group_fields
        return group_fields(cls.query(session), fields)

    @classmethod
    def metric_spec(cls, metrics, *, groups=(), session=None):
        from .orm_scoped_grouped_aggregation import metric_spec
        return metric_spec(cls.query(session), metrics, groups=groups)

    @classmethod
    def group_metric_statement(cls, groups, metrics, *, minimum=None, session=None):
        from .orm_scoped_grouped_aggregation import group_metric_statement
        return group_metric_statement(cls.query(session), groups, metrics, minimum=minimum)

    @classmethod
    def group_metrics(cls, groups, metrics, *, limit=100, minimum=None, session=None):
        from .orm_scoped_grouped_aggregation import group_metrics
        return group_metrics(cls.query(session), groups, metrics, limit=limit, minimum=minimum)

    @classmethod
    def group_counts(cls, groups, *, limit=100, session=None):
        from .orm_scoped_grouped_aggregation import group_counts
        return group_counts(cls.query(session), groups, limit=limit)

    @classmethod
    def group_distinct_counts(cls, groups, column, *, limit=100, session=None):
        from .orm_scoped_grouped_aggregation import group_distinct_counts
        return group_distinct_counts(cls.query(session), groups, column, limit=limit)

    @classmethod
    def group_null_counts(cls, groups, column, *, limit=100, session=None):
        from .orm_scoped_grouped_aggregation import group_null_counts
        return group_null_counts(cls.query(session), groups, column, limit=limit)

    @classmethod
    def group_average(cls, groups, column, *, limit=100, session=None):
        from .orm_scoped_grouped_aggregation import group_average
        return group_average(cls.query(session), groups, column, limit=limit)

    @classmethod
    def group_having_count(cls, groups, minimum, *, limit=100, session=None):
        from .orm_scoped_grouped_aggregation import group_having_count
        return group_having_count(cls.query(session), groups, minimum, limit=limit)

    @classmethod
    def grouped_fields(cls, groups, amount, *, session=None):
        from .orm_scoped_grouped_aggregation import grouped_fields
        return grouped_fields(cls.query(session), groups, amount)

    @classmethod
    def grouped_base(cls, groups, amount, *, session=None):
        from .orm_scoped_grouped_aggregation import grouped_base
        return grouped_base(cls.query(session), groups, amount)

    @classmethod
    def grouped_statistics(cls, groups, amount, *, limit=100, minimum_count=1, include_null=True, session=None):
        from .orm_scoped_grouped_aggregation import grouped_statistics
        return grouped_statistics(cls.query(session), groups, amount, limit=limit, minimum_count=minimum_count, include_null=include_null)

    @classmethod
    def grouped_null_counts(cls, groups, amount, *, session=None, **options):
        from .orm_scoped_grouped_aggregation import grouped_null_counts
        return grouped_null_counts(cls.query(session), groups, amount, **options)

    @classmethod
    def grouped_average(cls, groups, amount, *, session=None, **options):
        from .orm_scoped_grouped_aggregation import grouped_average
        return grouped_average(cls.query(session), groups, amount, **options)

    @classmethod
    def grouped_sum_range(cls, groups, amount, minimum, maximum, *, session=None, **options):
        from .orm_scoped_grouped_aggregation import grouped_sum_range
        return grouped_sum_range(cls.query(session), groups, amount, minimum, maximum, **options)

    @classmethod
    def grouped_top_sum(cls, groups, amount, *, limit=10, session=None):
        from .orm_scoped_grouped_aggregation import grouped_top_sum
        return grouped_top_sum(cls.query(session), groups, amount, limit=limit)

    @classmethod
    def grouped_count_inventory(cls, groups, amount, *, include_null=True, session=None):
        from .orm_scoped_grouped_aggregation import grouped_count_inventory
        return grouped_count_inventory(cls.query(session), groups, amount, include_null=include_null)

    @classmethod
    def grouped_require_budget(cls, groups, amount, *, maximum=100, session=None):
        from .orm_scoped_grouped_aggregation import grouped_require_budget
        return grouped_require_budget(cls.query(session), groups, amount, maximum=maximum)

    @classmethod
    def grouped_authorized_statistics(cls, groups, amount, *, actor, authorize, session=None, **options):
        from .orm_scoped_grouped_aggregation import grouped_authorized_statistics
        return grouped_authorized_statistics(cls.query(session), groups, amount, actor=actor, authorize=authorize, **options)

    @classmethod
    def identity_for_model(cls):
        from .orm_composite_identity import identity_for_model
        return identity_for_model(cls)

    @classmethod
    def identity_model_columns(cls):
        from .orm_composite_identity import identity_model_columns
        return identity_model_columns(cls)

    def identity_model_key(self):
        from .orm_composite_identity import identity_model_key
        return identity_model_key(self)

    @classmethod
    def identity_select_one(cls, attributes, *, session=None):
        from .orm_composite_identity import identity_for_model
        key = identity_for_model(cls).key(attributes)
        return cls.query(session).where_key(key[0] if len(key) == 1 else key).first()

    @classmethod
    def identity_require_one(cls, attributes, *, session=None):
        from .orm_composite_identity import identity_for_model
        key = identity_for_model(cls).key(attributes)
        return cls.query(session).where_key(key[0] if len(key) == 1 else key).first_or_fail()

    @classmethod
    def distinct_projection(cls, fields, *, session=None):
        from .orm_query_distinct_values import distinct_projection
        return distinct_projection(cls.query(session), fields)

    @classmethod
    def distinct_scoped_statement(cls, fields, *, session=None):
        from .orm_query_distinct_values import distinct_scoped_statement
        return distinct_scoped_statement(cls.query(session), fields)

    @classmethod
    def distinct_scoped_records(cls, fields, *, maximum=1000, session=None):
        from .orm_query_distinct_values import distinct_scoped_records
        return distinct_scoped_records(cls.query(session), fields, maximum=maximum)

    @classmethod
    def distinct_scoped_count(cls, fields, *, session=None):
        from .orm_query_distinct_values import distinct_scoped_count
        return distinct_scoped_count(cls.query(session), fields)

    @classmethod
    def distinct_nonnull_records(cls, fields, *, maximum=1000, session=None):
        from .orm_query_distinct_values import distinct_nonnull_records
        return distinct_nonnull_records(cls.query(session), fields, maximum=maximum)

    @classmethod
    def distinct_require_cardinality(cls, fields, maximum, *, session=None):
        from .orm_query_distinct_values import distinct_require_cardinality
        return distinct_require_cardinality(cls.query(session), fields, maximum)

    @classmethod
    def distinct_scoped_authorized(cls, fields, *, actor, authorize, session=None, **options):
        from .orm_query_distinct_values import distinct_scoped_authorized
        return distinct_scoped_authorized(cls.query(session), fields, actor=actor, authorize=authorize, **options)

    @classmethod
    def distinct_scoped_report(cls, fields, *, session=None, **options):
        from .orm_query_distinct_values import distinct_scoped_report
        return distinct_scoped_report(cls.query(session), fields, **options)

    @classmethod
    def distinct_scoped_page(cls, fields, *, page=1, per_page=50, nulls_first=False, session=None):
        from .orm_query_distinct_values import distinct_scoped_page
        return distinct_scoped_page(cls.query(session), fields, page=page, per_page=per_page, nulls_first=nulls_first)

    @classmethod
    def distinct_count_by(cls, fields, *, include_null=False, session=None):
        from .orm_query_distinct_count import distinct_count_by
        return distinct_count_by(cls.query(session), fields, include_null=include_null)

    @classmethod
    def distinct_frequencies(cls, fields, *, include_null=False, minimum=1, limit=100, session=None):
        from .orm_query_distinct_count import distinct_frequencies
        return distinct_frequencies(cls.query(session), fields, include_null=include_null, minimum=minimum, limit=limit)

    @classmethod
    def duplicate_groups(cls, fields, *, include_null=False, limit=100, session=None):
        from .orm_query_distinct_count import duplicate_groups
        return duplicate_groups(cls.query(session), fields, include_null=include_null, limit=limit)

    @classmethod
    def distinct_has_duplicates(cls, fields, *, include_null=False, session=None):
        from .orm_query_distinct_count import distinct_has_duplicates
        return distinct_has_duplicates(cls.query(session), fields, include_null=include_null)

    @classmethod
    def distinct_require_unique(cls, fields, *, include_null=False, session=None):
        from .orm_query_distinct_count import distinct_require_unique
        return distinct_require_unique(cls.query(session), fields, include_null=include_null)

    @classmethod
    def distinct_frequency_total(cls, fields, *, include_null=False, session=None):
        from .orm_query_distinct_count import distinct_frequency_total
        return distinct_frequency_total(cls.query(session), fields, include_null=include_null)

    @classmethod
    def distinct_most_common(cls, fields, *, include_null=False, limit=10, session=None):
        from .orm_query_distinct_count import distinct_most_common
        return distinct_most_common(cls.query(session), fields, include_null=include_null, limit=limit)

    @classmethod
    def distinct_singletons(cls, fields, *, include_null=False, limit=100, session=None):
        from .orm_query_distinct_count import distinct_singletons
        return distinct_singletons(cls.query(session), fields, include_null=include_null, limit=limit)

    @classmethod
    def distinct_frequency_coverage(cls, fields, *, include_null=False, session=None):
        from .orm_query_distinct_count import distinct_frequency_coverage
        return distinct_frequency_coverage(cls.query(session), fields, include_null=include_null)

    @classmethod
    def conditional_counts(cls, conditions, *, session=None):
        from .orm_query_conditional_aggregate import conditional_counts
        return conditional_counts(cls.query(session), conditions)

    @classmethod
    def conditional_metrics(cls, metrics, *, session=None):
        from .orm_query_conditional_aggregate import conditional_metrics
        return conditional_metrics(cls.query(session), metrics)

    @classmethod
    def conditional_sums(cls, field, conditions, *, session=None):
        from .orm_query_conditional_aggregate import conditional_sums
        return conditional_sums(cls.query(session), field, conditions)

    @classmethod
    def conditional_averages(cls, field, conditions, *, session=None):
        from .orm_query_conditional_aggregate import conditional_averages
        return conditional_averages(cls.query(session), field, conditions)

    @classmethod
    def conditional_non_null_counts(cls, field, conditions, *, session=None):
        from .orm_query_conditional_aggregate import conditional_non_null_counts
        return conditional_non_null_counts(cls.query(session), field, conditions)

    @classmethod
    def conditional_ranges(cls, field, condition, *, session=None):
        from .orm_query_conditional_aggregate import conditional_ranges
        return conditional_ranges(cls.query(session), field, condition)

    @classmethod
    def conditional_percentages(cls, conditions, *, session=None):
        from .orm_query_conditional_aggregate import conditional_percentages
        return conditional_percentages(cls.query(session), conditions)

    @classmethod
    def conditional_count_gate(cls, conditions, minimums, *, session=None):
        from .orm_query_conditional_aggregate import conditional_count_gate
        return conditional_count_gate(cls.query(session), conditions, minimums)

    @classmethod
    def aggregate_metric_statement(cls, groups, metrics, *, session=None):
        from .orm_query_grouped_aggregate import aggregate_metric_statement
        return aggregate_metric_statement(cls.query(session), groups, metrics)

    @classmethod
    def aggregate_metric_records(cls, groups, metrics, *, maximum=1000, session=None):
        from .orm_query_grouped_aggregate import aggregate_metric_records
        return aggregate_metric_records(cls.query(session), groups, metrics, maximum=maximum)

    @classmethod
    def aggregate_metric_threshold(cls, groups, metrics, metric, minimum, *, maximum=1000, session=None):
        from .orm_query_grouped_aggregate import aggregate_metric_threshold
        return aggregate_metric_threshold(cls.query(session), groups, metrics, metric, minimum, maximum=maximum)

    @classmethod
    def aggregate_metric_report(cls, groups, metrics, *, session=None, **options):
        from .orm_query_grouped_aggregate import aggregate_metric_report
        return aggregate_metric_report(cls.query(session), groups, metrics, **options)

    @classmethod
    def aggregate_metric_authorized(cls, groups, metrics, *, actor, authorize, session=None, **options):
        from .orm_query_grouped_aggregate import aggregate_metric_authorized
        return aggregate_metric_authorized(cls.query(session), groups, metrics, actor=actor, authorize=authorize, **options)

    @classmethod
    def projection_contract_records(cls, contract, *, session=None):
        from .orm_query_projection_records import projection_contract_records
        return projection_contract_records(cls.query(session), contract)

    @classmethod
    def projection_named(cls, contracts, name, *, session=None):
        from .orm_query_projection_records import projection_named
        return projection_named(cls.query(session), contracts, name)

    @classmethod
    def projection_contract_report(cls, contract, *, session=None):
        from .orm_query_projection_records import projection_contract_report
        return projection_contract_report(cls.query(session), contract)

    @classmethod
    def union_records(cls, right, *fields, session=None):
        from .orm_query_union_records import union_records
        return union_records(cls.query(session), right, *fields)

    @classmethod
    def intersect_records(cls, right, *fields, session=None):
        from .orm_query_union_records import intersect_records
        return intersect_records(cls.query(session), right, *fields)

    @classmethod
    def except_records(cls, right, *fields, session=None):
        from .orm_query_union_records import except_records
        return except_records(cls.query(session), right, *fields)

    @classmethod
    def set_query_overlap(cls, right, *fields, session=None):
        from .orm_query_union_records import set_query_overlap
        return set_query_overlap(cls.query(session), right, *fields)

    @classmethod
    def keyset_attribute(cls):
        from .orm_keyset_batches import keyset_attribute
        return keyset_attribute(cls)

    @classmethod
    def keyset_identity(cls, row):
        from .orm_keyset_batches import keyset_identity
        return keyset_identity(cls, row)

    @classmethod
    def keyset_page(cls, *, size=100, after=None, predicates=(), descending=False, session=None):
        from .orm_keyset_batches import keyset_page
        return keyset_page(cls, _session(session), size=size, after=after, predicates=predicates, descending=descending)

    @classmethod
    def keyset_pages(cls, *, size=100, after=None, predicates=(), descending=False, max_batches=10, session=None):
        from .orm_keyset_batches import keyset_pages
        return keyset_pages(cls, _session(session), size=size, after=after, predicates=predicates, descending=descending, max_batches=max_batches)

    @classmethod
    def keyset_checkpoint(cls, page, *, descending=False):
        from .orm_keyset_batches import keyset_checkpoint
        return keyset_checkpoint(cls, page, descending=descending)

    @classmethod
    def keyset_resume(cls, checkpoint, *, size=100, predicates=(), session=None):
        from .orm_keyset_batches import keyset_resume
        return keyset_resume(cls, _session(session), checkpoint, size=size, predicates=predicates)

    @classmethod
    def keyset_collect(cls, *, maximum=1000, session=None, **options):
        from .orm_keyset_batches import keyset_collect
        return keyset_collect(cls, _session(session), maximum=maximum, **options)

    @classmethod
    def keyset_process(cls, callback, *, session=None, **options):
        from .orm_keyset_batches import keyset_process
        return keyset_process(cls, _session(session), callback, **options)

    def field_changes(self, *, allowed):
        from .orm_model_update_field_snapshot import field_changes
        return field_changes(self, allowed=allowed)

    def audit_field_policy(self, fields):
        from .orm_model_update_field_snapshot import audit_field_policy
        return audit_field_policy(self, fields)

    def audit_field_values(self, fields):
        from .orm_model_update_field_snapshot import audit_field_values
        return audit_field_values(self, fields)

    def audit_change_fields(self, fields):
        from .orm_model_update_field_snapshot import audit_change_fields
        return audit_change_fields(self, fields)

    def audit_change_document(self, fields, *, actor, authorize):
        from .orm_model_update_field_snapshot import audit_change_document
        return audit_change_document(self, fields, actor=actor, authorize=authorize)

    def audit_snapshot_action(self, fields, callback):
        from .orm_model_update_field_snapshot import audit_snapshot_action
        return audit_snapshot_action(self, fields, callback)

    @classmethod
    def assignment_contract(cls, validators=None, *, required=(), guarded=()):
        from .orm_mass_assignment_policy import AssignmentPolicy, assignment_validation_contract
        return assignment_validation_contract(cls, AssignmentPolicy(cls._creation_fields(), guarded=guarded), validators or {}, required=required)

    @classmethod
    def create_authorized(cls, values, contract, *, actor, authorize, session=None):
        from .orm_mass_assignment_policy import assignment_create_model
        if not set(values) <= set(cls._creation_fields()):
            raise ValueError("Unfillable model attributes")
        result = assignment_create_model(_session(session), cls, values, contract, actor=actor, authorize=authorize)
        _session(session).flush()
        return result

    @classmethod
    def create_authorized_batch(cls, records, contract, *, actor, authorize, maximum=100, session=None):
        from itertools import islice
        from .orm_mass_assignment_policy import assignment_create_batch
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid batch budget")
        rows = tuple(islice(records, maximum + 1))
        if len(rows) > maximum or any(not set(row) <= set(cls._creation_fields()) for row in rows):
            raise ValueError("Invalid batch attributes")
        return assignment_create_batch(_session(session), cls, rows, contract, actor=actor, authorize=authorize, maximum=maximum)

    def update_authorized(self, values, contract, *, actor, authorize, session=None):
        from .orm_mass_assignment_policy import assignment_update_model
        if not set(values) <= set(type(self)._creation_fields()):
            raise ValueError("Unfillable model attributes")
        result = assignment_update_model(_session(session), self, values, contract, actor=actor, authorize=authorize)
        _session(session).flush()
        return result

    @classmethod
    def prevent_lazy_loading(cls, *, allowed=(), max_lazy=100, max_relationship_loads=1000, session=None):
        from .orm_lazy_load_guard import guard_lazy_loads
        return guard_lazy_loads(_session(session), allowed=allowed, max_lazy=max_lazy, max_relationship_loads=max_relationship_loads)

    @classmethod
    def monitor_lazy_loading(cls, *, max_lazy=100, max_relationship_loads=1000, session=None):
        from .orm_lazy_load_guard import guard_lazy_loads
        return guard_lazy_loads(_session(session), prevent=False, max_lazy=max_lazy, max_relationship_loads=max_relationship_loads)

    @classmethod
    def prevent_column_refresh(cls, *, session=None):
        from .orm_lazy_load_guard import guard_lazy_loads
        return guard_lazy_loads(_session(session), prevent=False, prevent_column_loads=True)

    def relationship_loaded(self, name):
        state = inspect(self)
        if name not in state.mapper.relationships:
            raise ValueError("Unknown relationship")
        return name not in state.unloaded

    @classmethod
    def retry_transaction(cls, db, operation, *, attempts=3, delay=0.05):
        from .orm_transaction_retry import transact
        return transact(db, lambda session: cls._invoke_retry_operation(session, operation), attempts=attempts, delay=delay)

    @classmethod
    def _invoke_retry_operation(cls, session, operation):
        from .orm_tools import sync_call
        return sync_call(operation, cls, session)

    @classmethod
    def retry_transaction_observed(cls, db, operation, policy, *, observe):
        from .orm_transaction_retry import transact_observed
        return transact_observed(db, lambda session: cls._invoke_retry_operation(session, operation), policy, observe=observe)

    @classmethod
    def retry_transaction_policy(cls, *, attempts=3, delay=0.05, cap=5):
        from .orm_transaction_retry import retry_policy
        return retry_policy(attempts=attempts, delay=delay, cap=cap)

    @classmethod
    def retry_transaction_budget(cls, policy):
        from .orm_transaction_retry import retry_budget_seconds
        return retry_budget_seconds(policy)
