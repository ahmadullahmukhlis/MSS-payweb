"""Signed async ORM keyset pagination using scoped queries."""
import hashlib
import hmac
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

    @staticmethod
    def _hidden(model):
        return set(getattr(model,"__hidden__",()))|{"password_hash","digest","secret"}

    def sort_fields(self,model,order):
        """Validate public keyset fields and return the effective sort order."""
        if not isinstance(model,type) or not issubclass(model,Model):raise TypeError("Expected model")
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:raise ValueError("Single integer primary key required")
        pk=mapper.get_property_by_column(mapper.primary_key[0]).key
        if not isinstance(order,(tuple,list)) or not 1<=len(order)<=8:raise ValueError("Invalid order")
        names=[];directions=[]
        def add(name,direction):
            if not isinstance(name,str) or name in names or name not in mapper.column_attrs or name in self._hidden(model) or direction not in ("asc","desc"):
                raise ValueError("Invalid or hidden sort field")
            prop=mapper.column_attrs[name]
            if len(prop.columns)!=1 or prop.columns[0].nullable or prop.columns[0].type.python_type is not int:
                raise ValueError("Non-null integer sort field required")
            names.append(name);directions.append(direction)
        for row in order:
            if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError("Invalid order entry")
            add(*row)
        if pk not in names:add(pk,directions[-1])
        elif names[-1]!=pk:raise ValueError("Primary key must be last")
        return tuple(zip(names,directions))

    def projection_fields(self,model,fields):
        if not isinstance(model,type) or not issubclass(model,Model):raise TypeError("Expected model")
        mapper=inspect(model)
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64 or any(not isinstance(v,str) or v not in mapper.column_attrs for v in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid projection")
        if set(fields)&self._hidden(model):raise ValueError("Hidden projection field")
        return tuple(fields)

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
        sort=self.sort_fields(model,order)
        names,directions=map(list,zip(*sort))
        columns=[mapper.column_attrs[name].columns[0] for name in names]
        binding=hmac.new(self.signer.key,json.dumps([model.__module__,model.__qualname__,
            mapper.local_table.fullname,scope,list(zip(names,directions)),per_page],
            separators=(",",":")).encode(),hashlib.sha256).hexdigest()
        def checked(values):
            if not isinstance(values,list) or len(values)!=len(names) or any(type(v) is not int or not -(2**63)<=v<2**63 for v in values):
                raise ValueError("Invalid cursor position")
            return values
        backward=False;position=None
        if cursor is not None:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:raise ValueError("Invalid cursor")
            value=self.signer.verify_for("async-sorted-cursor-v2",cursor)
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
            return self.signer.sign_for("async-sorted-cursor-v2",
                [binding,reverse,checked([getattr(row,n) for n in names])],ttl=self.ttl)
        next_cursor=token(rows[-1],False) if rows and (more if not backward else cursor is not None) else None
        previous_cursor=token(rows[0],True) if rows and (more if backward else cursor is not None) else None
        data=[]
        for row in rows:
            result=row if project is None else project(row)
            data.append(await result if isawaitable(result) else result)
        return {"data":data,"per_page":per_page,"next_cursor":next_cursor,"previous_cursor":previous_cursor}

    def _position(self,cursor,backward):
        if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:raise ValueError("Invalid cursor")
        payload=self.signer.verify_for("async-sorted-cursor-v2",cursor)
        if not isinstance(payload,list) or len(payload)!=3 or payload[1] is not backward:
            raise ValueError("Cursor direction mismatch")
        position=payload[2]
        if not isinstance(position,list) or not 1<=len(position)<=9 or any(type(v) is not int or not -(2**63)<=v<2**63 for v in position):
            raise ValueError("Invalid cursor position")
        return tuple(position)

    async def pages(self,model,session,*filters,scope,order,per_page=20,cursor=None,
                    maximum_pages=100,project=None,backward=False):
        if type(backward) is not bool or type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid page budget")
        if backward and cursor is None:raise ValueError("Backward traversal requires a previous cursor")
        seen=set()
        if cursor is not None:seen.add(self._position(cursor,backward))
        key="previous_cursor" if backward else "next_cursor"
        for _ in range(maximum_pages):
            page=await self.page(model,session,*filters,scope=scope,order=order,per_page=per_page,cursor=cursor,project=project)
            following=page[key]
            if following is not None:
                position=self._position(following,backward)
                if position in seen:raise RuntimeError("Cursor did not progress")
                seen.add(position)
            yield page
            if following is None:return
            cursor=following
        raise ValueError("Page budget exceeded")

    async def rows(self,model,session,*filters,maximum=1000,backward=False,**options):
        from contextlib import aclosing
        if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid row budget")
        count=0
        async with aclosing(self.pages(model,session,*filters,backward=backward,**options)) as pages:
            async for page in pages:
                items=page["data"]
                if count+len(items)>maximum:raise ValueError("Row budget exceeded")
                count+=len(items)
                for item in reversed(items) if backward else items:yield item

    async def collect(self,model,session,*filters,**options):
        from contextlib import aclosing
        async with aclosing(self.rows(model,session,*filters,**options)) as rows:
            return [row async for row in rows]

    async def page_ids(self,model,session,*filters,**options):
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:raise ValueError("Single primary key required")
        name=mapper.get_property_by_column(mapper.primary_key[0]).key
        return await self.page(model,session,*filters,project=lambda row:getattr(row,name),**options)

    async def project_fields(self,model,session,*filters,fields,**options):
        fields=self.projection_fields(model,fields)
        return await self.page(model,session,*filters,project=lambda row:{k:getattr(row,k) for k in fields},**options)

    async def first_item(self,model,session,*filters,scope,order,project=None):
        page=await self.page(model,session,*filters,scope=scope,order=order,per_page=1,project=project)
        return page["data"][0] if page["data"] else None

    async def has_items(self,model,session,*filters,scope,order):
        return await self.first_item(model,session,*filters,scope=scope,order=order) is not None

    async def authorized_page(self,model,session,*filters,actor,authorize,scope,**options):
        if actor is None or not callable(authorize):raise PermissionError("Cursor query denied")
        allowed=authorize(actor,scope)
        if isawaitable(allowed):allowed=await allowed
        if allowed is not True:raise PermissionError("Cursor query denied")
        return await self.page(model,session,*filters,scope=scope,**options)

    async def _authorize_projection(self,model,actor,authorize,scope,order,fields):
        if actor is None or not callable(authorize):raise PermissionError("Cursor projection denied")
        fields=self.projection_fields(model,fields)
        sort=self.sort_fields(model,order)
        for action,names in (("sort",tuple(n for n,_ in sort)),("read",fields)):
            for name in names:
                allowed=authorize(actor,scope,model,action,name)
                if isawaitable(allowed):allowed=await allowed
                if allowed is not True:raise PermissionError("Cursor projection denied")
        return sort,fields

    async def authorized_projection(self,model,session,*filters,actor,authorize,scope,order,fields,**options):
        self.sort_fields(model,order)
        order=tuple(tuple(row) for row in order)
        _,fields=await self._authorize_projection(model,actor,authorize,scope,order,fields)
        return await self.project_fields(model,session,*filters,scope=scope,order=order,fields=fields,**options)

    async def projected_pages(self,model,session,*filters,fields,**options):
        from contextlib import aclosing
        fields=self.projection_fields(model,fields)
        async with aclosing(self.pages(model,session,*filters,project=lambda row:{k:getattr(row,k) for k in fields},**options)) as pages:
            async for page in pages:yield page

    async def projected_collect(self,model,session,*filters,fields,**options):
        fields=self.projection_fields(model,fields)
        return await self.collect(model,session,*filters,project=lambda row:{k:getattr(row,k) for k in fields},**options)

    async def authorized_projected_pages(self,model,session,*filters,actor,authorize,scope,order,fields,per_page=20,cursor=None,maximum_pages=100,backward=False):
        if type(backward) is not bool or type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid page budget")
        if backward and cursor is None:raise ValueError("Backward traversal requires a previous cursor")
        order=tuple(tuple(row) for row in order) if isinstance(order,(list,tuple)) else order
        self.sort_fields(model,order);fields=self.projection_fields(model,fields)
        seen=set()
        if cursor is not None:seen.add(self._position(cursor,backward))
        key="previous_cursor" if backward else "next_cursor"
        for _ in range(maximum_pages):
            # Recheck policy on every page, not just the initial admission.
            page=await self.authorized_projection(model,session,*filters,actor=actor,authorize=authorize,scope=scope,order=order,fields=fields,per_page=per_page,cursor=cursor)
            following=page[key]
            if following is not None:
                position=self._position(following,backward)
                if position in seen:raise RuntimeError("Cursor did not progress")
                seen.add(position)
            yield page
            if following is None:return
            cursor=following
        raise ValueError("Page budget exceeded")
