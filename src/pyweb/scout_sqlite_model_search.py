"""Authorized ORM hydration of SQLite FTS candidates.

Use a factory returning a fresh connection for each search. The connection
belongs to this adapter. Search-index ranking is not record authorization.
"""
from contextlib import closing
import sqlite3
from sqlalchemy.exc import SQLAlchemyError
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

    def filled_page(self, principal, query, *, limit=20, offset=0, scan_budget=500, batch_size=100):
        """Fill a result page from authorized rows within a bounded index scan.

        Use an index dedicated to one authorization boundary. Continuation is
        a candidate offset, not a count of visible records. Concurrent index
        updates can shift offsets across requests.
        """
        if principal is None or sync_call(self.authorize,principal) is not True:
            raise PermissionError("Search denied")
        search_page(limit,offset)
        literal_query(query)
        if type(scan_budget) is not int or not limit<=scan_budget<=1000 or type(batch_size) is not int or not 1<=batch_size<=100:
            raise ValueError("Invalid scan policy")
        items=[];seen=set();position=offset;consumed=0;terminal=False
        with closing(self.connection_factory()) as connection, self.db.transaction() as session:
            # Pin the SQLite read snapshot for all index pages in this call.
            if not connection.in_transaction:connection.execute("BEGIN")
            engine=SQLiteSearch(connection)
            condition=predicate(sync_call(self.scope,principal,self.model,session))
            base=select(self.model).where(condition,*global_predicates(self.model,session))
            if issubclass(self.model,SoftDeletes):base=base.where(self.model.deleted_at.is_(None))
            while consumed<scan_budget and position<=100000 and len(items)<limit:
                count=min(batch_size,scan_budget-consumed,100001-position)
                batch_start=position
                candidates=engine.search(query,limit=count,offset=position)
                ids=hydration_hit_identities(list(candidates),limit=count)
                if not ids:
                    terminal=True;break
                if seen.intersection(ids):raise ValueError("Duplicate indexed candidate")
                seen.update(ids)
                rows={getattr(row,self.pk.key):row for row in session.scalars(base.where(self.pk.in_(ids))).unique()}
                for key in ids:
                    position+=1;consumed+=1
                    if key in rows:items.append(sync_call(self.project,rows[key]))
                    if len(items)==limit:break
                if len(ids)<count:
                    # An incomplete candidate batch proves exhaustion only
                    # if all candidates in that batch were consumed.
                    if position==batch_start+len(ids):terminal=True
                    break
        return {"items":items,"returned":len(items),"offset":offset,"limit":limit,
                "next_offset":None if terminal or position>100000 else position}

    def router(self, current_user, *, path="/search", fill=False, scan_budget=500, batch_size=100):
        if not callable(current_user) or not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid search route")
        if type(fill) is not bool or type(scan_budget) is not int or not 100<=scan_budget<=1000 or type(batch_size) is not int or not 1<=batch_size<=100:
            raise ValueError("Invalid search route scan policy")
        router = APIRouter()
        @router.get(path)
        def search(response: Response, q: str = Query(min_length=1, max_length=256),
                   limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=100000),
                   user=Depends(current_user)):
            try:
                literal_query(q)
            except (ValueError,UnicodeError):
                raise HTTPException(422,"Invalid search query",headers=_PRIVATE) from None
            try:
                operation=(lambda: self.filled_page(user,q,limit=limit,offset=offset,scan_budget=scan_budget,batch_size=batch_size)) if fill else (lambda: self.page(user,q,limit=limit,offset=offset))
                result=search_result(operation,headers=_PRIVATE)
            except (sqlite3.Error,SQLAlchemyError):
                raise HTTPException(502,"Search provider unavailable",headers=_PRIVATE) from None
            response.headers.update(_PRIVATE)
            return result
        return router
