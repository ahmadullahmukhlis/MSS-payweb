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
            raise RuntimeError("Nested Eloquent transactions are not supported")
        with db.transaction() as session:
            scope={"session":session,"owner":_owner(),"active":True}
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
