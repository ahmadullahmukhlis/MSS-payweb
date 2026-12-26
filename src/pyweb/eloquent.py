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

    def fill(self, values, *, allowed=None):
        fields = set(self.__fillable__)
        if allowed is not None:
            fields.intersection_update(allowed)
        return super().fill(values, allowed=fields)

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
