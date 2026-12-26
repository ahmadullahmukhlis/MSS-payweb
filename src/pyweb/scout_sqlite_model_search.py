"""Authorized ORM hydration of SQLite FTS candidates.

Use a factory returning a fresh connection for each search. The connection
belongs to this adapter. Search-index ranking is not record authorization.
"""
from contextlib import closing
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import inspect, select, Integer
from .database import Model, SoftDeletes
from .orm_tools import global_predicates, predicate, sync_call
from .scout_sqlite_fts import SQLiteSearch, literal_query, search_page
from .scout_hydration import hydration_hit_identities
from .scout_search_errors import search_result

_PRIVATE = {"Cache-Control": "private, no-store"}


class SQLiteModelSearch:
    def __init__(self, db, model, connection_factory, *, scope, project, authorize):
        if not isinstance(model, type) or not issubclass(model, Model):
            raise TypeError("Mapped model required")
        if not all(callable(fn) for fn in (connection_factory, scope, project, authorize)):
            raise TypeError("Explicit search policies required")
        mapper = inspect(model)
        if len(mapper.primary_key) != 1 or not isinstance(mapper.primary_key[0].type, Integer):
            raise ValueError("Integer primary key required")
        self.pk = getattr(model, mapper.get_property_by_column(mapper.primary_key[0]).key)
        self.db, self.model = db, model
        self.connection_factory, self.scope, self.project, self.authorize = connection_factory, scope, project, authorize

    def page(self, principal, query, *, limit=20, offset=0):
        if principal is None or sync_call(self.authorize, principal) is not True:
            raise PermissionError("Search denied")
        search_page(limit, offset)
        literal_query(query)
        with closing(self.connection_factory()) as connection:
            candidates = SQLiteSearch(connection).search(query, limit=limit, offset=offset)
        ids = hydration_hit_identities(list(candidates), limit=limit)
        if not ids:
            return {"items": [], "returned": 0, "offset": offset, "limit": limit, "next_offset": None}
        with self.db.transaction() as session:
            condition = predicate(sync_call(self.scope, principal, self.model, session))
            statement = select(self.model).where(condition, self.pk.in_(ids),
                                                *global_predicates(self.model, session))
            if issubclass(self.model, SoftDeletes):
                statement = statement.where(self.model.deleted_at.is_(None))
            rows = {getattr(row, self.pk.key): row for row in session.scalars(statement).unique()}
            items = [sync_call(self.project, rows[key]) for key in ids if key in rows]
        return {"items": items, "returned": len(items), "offset": offset, "limit": limit,
                "next_offset": offset + limit if len(ids) == limit and offset + limit <= 100000 else None}

    def router(self, current_user, *, path="/search"):
        if not callable(current_user) or not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid search route")
        router = APIRouter()
        @router.get(path)
        def search(response: Response, q: str = Query(min_length=1, max_length=256),
                   limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=100000),
                   user=Depends(current_user)):
            try:
                result = search_result(lambda: self.page(user, q, limit=limit, offset=offset),
                                       headers=_PRIVATE)
            except PermissionError:
                raise HTTPException(403, "Search denied", headers=_PRIVATE) from None
            response.headers.update(_PRIVATE)
            return result
        return router
