"""Signed forward/backward keyset pagination for non-null integer ORM columns.

The trusted application chooses the sort fields and scope identity, and must
reapply its authorization filters on every request. Cursors are signed, not
encrypted. Changes to rows between requests can alter traversal.
"""
from hashlib import sha256
import json
from sqlalchemy import inspect
from sqlalchemy.sql.elements import ColumnElement
from .database import Model
from .security import Signer
from .orm_keyset_query import keyset_statement


class SortedCursorPaginator:
    def __init__(self,key,*,ttl=900):
        if type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid cursor lifetime")
        self.signer=Signer(key)
        self.ttl=ttl

    def page(self,model,session,*filters,scope,order,per_page=20,cursor=None):
        if not isinstance(model,type) or not issubclass(model,Model):
            raise TypeError("Expected model")
        if not isinstance(scope,str) or not 1<=len(scope.encode("utf-8"))<=512 or any(ord(c)<32 for c in scope):
            raise ValueError("Invalid scope")
        if type(per_page) is not int or not 1<=per_page<=100:
            raise ValueError("Invalid page size")
        if not filters or any(not isinstance(f,ColumnElement) for f in filters):
            raise ValueError("Explicit SQL filters required")
        if not isinstance(order,(list,tuple)) or not 1<=len(order)<=8:
            raise ValueError("Invalid sort inventory")
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:
            raise ValueError("Single integer primary key required")
        pk=mapper.get_property_by_column(mapper.primary_key[0]).key
        names=[];directions=[];columns=[]
        for entry in order:
            if not isinstance(entry,(tuple,list)) or len(entry)!=2:
                raise ValueError("Invalid sort field")
            name,direction=entry
            if not isinstance(name,str) or name in names or name not in mapper.column_attrs or direction not in ("asc","desc"):
                raise ValueError("Invalid sort order")
            prop=mapper.column_attrs[name]
            if len(prop.columns)!=1:
                raise ValueError("Expected a mapped column")
            col=prop.columns[0]
            if col.nullable or col.type.python_type is not int:
                raise ValueError("Non-null integer sort columns required")
            names.append(name);directions.append(direction);columns.append(col)
        if pk not in names:
            if mapper.primary_key[0].type.python_type is not int:
                raise ValueError("Integer primary key required")
            names.append(pk);directions.append(directions[-1]);columns.append(mapper.primary_key[0])
        elif names[-1]!=pk:
            raise ValueError("Primary key must be the final sort field")
        binding=sha256(json.dumps([model.__module__,model.__qualname__,mapper.local_table.fullname,
                    scope,list(zip(names,directions)),per_page],separators=(",",":")).encode()).hexdigest()
        def checked(position):
            if not isinstance(position,list) or len(position)!=len(names) or any(
                type(v) is not int or not -(2**63)<=v<2**63 for v in position):
                raise ValueError("Invalid cursor position")
            return position
        backward=False;position=None
        if cursor is not None:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:
                raise ValueError("Invalid cursor")
            payload=self.signer.verify_for("sorted-cursor-v1",cursor)
            if not isinstance(payload,list) or len(payload)!=3 or payload[0]!=binding or type(payload[1]) is not bool:
                raise ValueError("Cursor scope mismatch")
            backward=payload[1];position=checked(payload[2])
        stmt=model.query(session).filter(*filters)._select()
        stmt=keyset_statement(stmt,columns,directions,position=position,limit=per_page,backward=backward)
        rows=list(session.scalars(stmt).unique())
        more=len(rows)>per_page
        rows=rows[:per_page]
        if backward:rows.reverse()
        def token(row,reverse):
            values=checked([getattr(row,name) for name in names])
            return self.signer.sign_for("sorted-cursor-v1",[binding,reverse,values],ttl=self.ttl)
        return {"data":rows,"per_page":per_page,
                "next_cursor":token(rows[-1],False) if rows and (more if not backward else cursor is not None) else None,
                "previous_cursor":token(rows[0],True) if rows and (more if backward else cursor is not None) else None}


    def pages(self,model,session,*filters,scope,order,per_page=20,cursor=None,
              backward=False,maximum_pages=100):
        """Walk pages in one direction with a bounded number of queries."""
        if type(backward) is not bool or type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid traversal policy")
        if backward and cursor is None:
            raise ValueError("Backward traversal requires a previous cursor")
        if cursor is not None:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:
                raise ValueError("Invalid cursor")
            payload=self.signer.verify_for("sorted-cursor-v1",cursor)
            if not isinstance(payload,list) or len(payload)!=3 or payload[1] is not backward:
                raise ValueError("Cursor direction mismatch")
        key="previous_cursor" if backward else "next_cursor"
        seen=set()
        for _ in range(maximum_pages):
            page=self.page(model,session,*filters,scope=scope,order=order,
                           per_page=per_page,cursor=cursor)
            yield page
            next_cursor=page[key]
            if next_cursor is None:
                return
            # Tokens can contain changing timestamps; compare positions too.
            payload=self.signer.verify_for("sorted-cursor-v1",next_cursor)
            position=tuple(payload[2])
            if next_cursor==cursor or position in seen:
                raise RuntimeError("Cursor did not progress")
            seen.add(position)
            cursor=next_cursor
        raise ValueError("Page budget exceeded")

    def collect(self,model,session,*filters,scope,order,per_page=20,
                maximum=1000,maximum_pages=100,cursor=None,backward=False):
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid record budget")
        rows=[]
        for page in self.pages(model,session,*filters,scope=scope,order=order,
                per_page=per_page,maximum_pages=maximum_pages,cursor=cursor,backward=backward):
            if len(rows)+len(page["data"])>maximum:
                raise ValueError("Record budget exceeded")
            rows.extend(reversed(page["data"]) if backward else page["data"])
        return rows

    def project_page(self,model,session,*filters,project,**options):
        from .orm_tools import sync_call
        if not callable(project):
            raise TypeError("Expected projection")
        page=self.page(model,session,*filters,**options)
        return {**page,"data":[sync_call(project,row) for row in page["data"]]}

    def page_ids(self,model,session,*filters,**options):
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:
            raise ValueError("Expected one primary key")
        key=mapper.get_property_by_column(mapper.primary_key[0]).key
        return self.project_page(model,session,*filters,project=lambda row:getattr(row,key),**options)

    def first_item(self,model,session,*filters,scope,order):
        page=self.page(model,session,*filters,scope=scope,order=order,per_page=1)
        return page["data"][0] if page["data"] else None

    def has_items(self,model,session,*filters,scope,order):
        return self.first_item(model,session,*filters,scope=scope,order=order) is not None

    def map_pages(self,model,session,*filters,project,**options):
        from .orm_tools import sync_call
        if not callable(project):
            raise TypeError("Expected projection")
        for page in self.pages(model,session,*filters,**options):
            yield {**page,"data":[sync_call(project,row) for row in page["data"]]}
