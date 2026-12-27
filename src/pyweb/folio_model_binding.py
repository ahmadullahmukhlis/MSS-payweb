"""Explicit scoped ORM bindings for Folio page parameters."""
from copy import deepcopy
from fastapi import HTTPException
from sqlalchemy import inspect, select
from .database import Model, SoftDeletes
from .folio_binding import positive_id
from .orm_tools import column, global_predicates, predicate, sync_call


def unavailable():
    return HTTPException(404, "Page unavailable", headers={"Cache-Control": "no-store"})


class ModelBinding:
    """Resolve one row, project within the transaction and fail closed.

    Scope and authorize are application policies, not user-provided SQL.
    A non-primary binding column should have a database uniqueness constraint.
    """
    def __init__(self, db, model, *, scope, authorize, fields, key=None, parse=positive_id,
                 include_deleted=False):
        if not isinstance(model, type) or not issubclass(model, Model):
            raise TypeError("Mapped model required")
        if not all(callable(fn) for fn in (scope, authorize, parse)) or type(include_deleted) is not bool:
            raise TypeError("Explicit binding policies required")
        mapper = inspect(model)
        if key is None:
            if len(mapper.primary_key) != 1:
                raise ValueError("Explicit key required for composite identity")
            key = mapper.get_property_by_column(mapper.primary_key[0]).key
        hidden = set(getattr(model, "__hidden__", ())) | {"password_hash", "digest", "secret", "remember_token"}
        if not isinstance(fields, (tuple, list)) or not 1 <= len(fields) <= 64:
            raise ValueError("Explicit projection required")
        if any(not isinstance(name, str) or name in hidden for name in fields) or len(set(fields)) != len(fields):
            raise ValueError("Invalid projection")
        if not isinstance(key,str) or not key or key in hidden:
            raise ValueError("Hidden binding key")
        self.key = column(model, key)
        self.columns = tuple(column(model, name) for name in fields)
        self.fields = tuple(fields)
        self.db, self.model, self.scope, self.authorize = db, model, scope, authorize
        self.parse, self.include_deleted = parse, include_deleted

    def __call__(self, request, raw):
        if not isinstance(raw,str) or len(raw)>4096:
            raise unavailable()
        try:
            value = sync_call(self.parse, raw)
        except (ValueError, TypeError, HTTPException):
            raise unavailable() from None
        if value is None or type(value) is bool:
            raise unavailable()
        with self.db.transaction() as session:
            condition = predicate(sync_call(self.scope, request, self.model, session))
            statement = select(self.model).where(self.key == value, condition,
                                                *global_predicates(self.model, session))
            if issubclass(self.model, SoftDeletes) and not self.include_deleted:
                statement = statement.where(self.model.deleted_at.is_(None))
            rows = list(session.scalars(statement.limit(2)))
            if len(rows) != 1:
                raise unavailable()
            row = rows[0]
            if sync_call(self.authorize, request, row) is not True:
                raise unavailable()
            return deepcopy({name: getattr(row, name) for name in self.fields})
