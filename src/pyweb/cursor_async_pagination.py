"""Signed async ORM keyset pagination using scoped queries."""
import hashlib
import json
from inspect import isawaitable
from sqlalchemy import inspect, select
from .database import Model, SoftDeletes
from .orm_tools import global_predicates, predicate
from .orm_keyset_query import keyset_statement
from .security import Signer


class AsyncCursorPaginator:
    """Tokens bind model, trusted application scope, sort and size.

    The caller must reapply current authorization filters on every page.
    Tokens are signed, not encrypted; traversal is not a database snapshot.
    """

    def __init__(self,key,*,ttl=900):
        self.signer=Signer(key)
        if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid lifetime")
        self.ttl=ttl

    async def page(self,model,session,*filters,scope,order,per_page=20,cursor=None,project=None):
        if not isinstance(model,type) or not issubclass(model,Model):
            raise TypeError("Expected model")
        if not isinstance(scope,str) or not 1<=len(scope.encode())<=512 or any(ord(c)<32 for c in scope):
            raise ValueError("Invalid scope")
        if type(per_page) is not int or not 1<=per_page<=100 or not filters:
            raise ValueError("Invalid page or missing scope predicates")
        if project is not None and not callable(project):raise TypeError("Expected projection")
        filters=tuple(predicate(f) for f in filters)
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:raise ValueError("Single integer primary key required")
        pk=mapper.get_property_by_column(mapper.primary_key[0]).key
        if not isinstance(order,(tuple,list)) or not 1<=len(order)<=8:raise ValueError("Invalid order")
        names=[]; directions=[]; columns=[]
        def add(name,direction):
            if not isinstance(name,str) or name in names or name not in mapper.column_attrs or direction not in ("asc","desc"):
                raise ValueError("Invalid sort field")
            prop=mapper.column_attrs[name]
            if len(prop.columns)!=1 or prop.columns[0].nullable or prop.columns[0].type.python_type is not int:
                raise ValueError("Non-null integer sort field required")
            names.append(name);directions.append(direction);columns.append(prop.columns[0])
        for row in order:
            if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError("Invalid order entry")
            add(*row)
        if pk not in names:add(pk,directions[-1])
        elif names[-1]!=pk:raise ValueError("Primary key must be last")
        binding=hashlib.sha256(json.dumps([model.__module__,model.__qualname__,
            mapper.local_table.fullname,scope,list(zip(names,directions)),per_page],
            separators=(",",":")).encode()).hexdigest()
        def checked(values):
            if not isinstance(values,list) or len(values)!=len(names) or any(type(v) is not int or not -(2**63)<=v<2**63 for v in values):
                raise ValueError("Invalid cursor position")
            return values
        backward=False;position=None
        if cursor is not None:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:raise ValueError("Invalid cursor")
            value=self.signer.verify_for("async-sorted-cursor-v1",cursor)
            if not isinstance(value,list) or len(value)!=3 or value[0]!=binding or type(value[1]) is not bool:
                raise ValueError("Cursor scope mismatch")
            backward=value[1];position=checked(value[2])
        stmt=select(model).where(*filters,*global_predicates(model,session.sync_session))
        if issubclass(model,SoftDeletes):stmt=stmt.where(model.deleted_at.is_(None))
        stmt=keyset_statement(stmt,columns,directions,position=position,limit=per_page,backward=backward)
        rows=(await session.scalars(stmt)).unique().all()
        more=len(rows)>per_page;rows=rows[:per_page]
        if backward:rows.reverse()
        def token(row,reverse):
            return self.signer.sign_for("async-sorted-cursor-v1",
                [binding,reverse,checked([getattr(row,n) for n in names])],ttl=self.ttl)
        next_cursor=token(rows[-1],False) if rows and (more if not backward else cursor is not None) else None
        previous_cursor=token(rows[0],True) if rows and (more if backward else cursor is not None) else None
        data=[]
        for row in rows:
            result=row if project is None else project(row)
            data.append(await result if isawaitable(result) else result)
        return {"data":data,"per_page":per_page,"next_cursor":next_cursor,"previous_cursor":previous_cursor}

    async def pages(self,model,session,*filters,scope,order,per_page=20,cursor=None,maximum_pages=100,project=None):
        if type(maximum_pages) is not int or not 1<=maximum_pages<=1000:raise ValueError("Invalid page budget")
        if cursor is not None:
            payload=self.signer.verify_for("async-sorted-cursor-v1",cursor)
            if not isinstance(payload,list) or len(payload)!=3 or payload[1] is not False:raise ValueError("Forward cursor required")
        for _ in range(maximum_pages):
            page=await self.page(model,session,*filters,scope=scope,order=order,per_page=per_page,cursor=cursor,project=project)
            yield page
            following=page["next_cursor"]
            if following is None:return
            cursor=following
        raise ValueError("Page budget exceeded")
