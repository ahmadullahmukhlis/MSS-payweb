"""Signed keyset pagination over an explicitly filtered single-integer-key model."""
from sqlalchemy import inspect
from .database import Model
from .security import Signer


class CursorPaginator:
    def __init__(self,key,*,ttl=900):
        if not isinstance(key,bytes) or len(key)<32:
            raise ValueError('Expected at least 32 bytes of signing key')
        if type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError('Invalid cursor lifetime')
        self.signer=Signer(key)
        self.ttl=ttl

    def page(self,model,session,*filters,scope,per_page=20,cursor=None,descending=False):
        """Build a new ORM query; caller must supply all authorization filters on every page."""
        if not isinstance(model,type) or not issubclass(model,Model):
            raise TypeError('Expected a PyWeb model')
        if not isinstance(scope,str) or not 1<=len(scope)<=512 or any(ord(c)<32 for c in scope):
            raise ValueError('Expected server-defined query scope')
        if type(per_page) is not int or not 1<=per_page<=100 or type(descending) is not bool:
            raise ValueError('Invalid page options')
        mapper=inspect(model)
        if len(mapper.primary_key)!=1 or mapper.primary_key[0].type.python_type is not int:
            raise ValueError('Cursor pagination requires a single integer primary key')
        column=mapper.primary_key[0]
        name=mapper.get_property_by_column(column).key
        identity=['pyweb:cursor:v1',model.__module__,model.__qualname__,mapper.local_table.fullname,
                  scope,per_page,descending]
        query=model.query(session).filter(*filters)
        if cursor is not None:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=4096:
                raise ValueError('Invalid or expired cursor')
            try:
                payload=self.signer.verify(cursor)
                if not isinstance(payload,list) or len(payload)!=2 or payload[0]!=identity:
                    raise ValueError
                last=payload[1]
                if type(last) is not int or not -(2**63)<=last<2**63:
                    raise ValueError
            except (ValueError,TypeError,OverflowError,UnicodeError):
                raise ValueError('Invalid or expired cursor') from None
            query=query.filter(column<last if descending else column>last)
        rows=query.order_by(name,descending=descending).limit(per_page+1).get()
        more=len(rows)>per_page
        rows=rows[:per_page]
        next_cursor=None
        if more:
            last=getattr(rows[-1],name)
            if type(last) is not int or not -(2**63)<=last<2**63:
                raise ValueError('Primary key outside supported cursor range')
            next_cursor=self.signer.sign([identity,last],ttl=self.ttl)
        return {'data':rows,'per_page':per_page,'has_more':more,'next_cursor':next_cursor}


    def first_page(self,model,session,*filters,scope,per_page=20,descending=False):
        return self.page(model,session,*filters,scope=scope,per_page=per_page,descending=descending)

    def resume_page(self,model,session,*filters,scope,cursor,per_page=20,descending=False):
        if not isinstance(cursor,str) or not cursor:
            raise ValueError("Cursor required")
        return self.page(model,session,*filters,scope=scope,per_page=per_page,cursor=cursor,descending=descending)

    def pages(self,model,session,*filters,scope,per_page=20,descending=False,cursor=None,maximum_pages=100):
        if type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid page budget")
        for _ in range(maximum_pages):
            row=self.page(model,session,*filters,scope=scope,per_page=per_page,cursor=cursor,descending=descending)
            yield row
            if not row["has_more"]:
                return
            next_cursor=row["next_cursor"]
            if not next_cursor or next_cursor==cursor:
                raise RuntimeError("Invalid pagination progress")
            cursor=next_cursor
        raise ValueError("Page budget exceeded")

    def collect(self,model,session,*filters,scope,per_page=20,descending=False,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid record budget")
        rows=[]
        for page in self.pages(model,session,*filters,scope=scope,per_page=per_page,descending=descending,maximum_pages=min(1000,maximum+1)):
            rows.extend(page["data"])
            if len(rows)>maximum:
                raise ValueError("Record budget exceeded")
        return rows

    def project_page(self,model,session,*filters,scope,project,per_page=20,cursor=None,descending=False):
        from .orm_tools import sync_call
        if not callable(project):
            raise TypeError("Expected projection")
        result=self.page(model,session,*filters,scope=scope,per_page=per_page,cursor=cursor,descending=descending)
        return {**result,"data":[sync_call(project,row) for row in result["data"]]}

    def first_item(self,model,session,*filters,scope,descending=False):
        result=self.first_page(model,session,*filters,scope=scope,per_page=1,descending=descending)
        return result["data"][0] if result["data"] else None

    def has_items(self,model,session,*filters,scope):
        return self.first_item(model,session,*filters,scope=scope) is not None

    def page_ids(self,model,session,*filters,scope,per_page=20,cursor=None,descending=False):
        mapper=inspect(model)
        if len(mapper.primary_key)!=1:
            raise ValueError("Expected one primary key")
        name=mapper.get_property_by_column(mapper.primary_key[0]).key
        return self.project_page(model,session,*filters,scope=scope,project=lambda row:getattr(row,name),per_page=per_page,cursor=cursor,descending=descending)

    def cursor_metadata(self,page):
        if not isinstance(page,dict) or not {"data","per_page","has_more","next_cursor"}<=page.keys():
            raise ValueError("Invalid cursor page")
        return {"count":len(page["data"]),"per_page":page["per_page"],"has_more":page["has_more"],"next_cursor":page["next_cursor"]}

    def map_pages(self,model,session,*filters,scope,project,per_page=20,descending=False,maximum_pages=100):
        from .orm_tools import sync_call
        if not callable(project):
            raise TypeError("Expected projection")
        for page in self.pages(model,session,*filters,scope=scope,per_page=per_page,descending=descending,maximum_pages=maximum_pages):
            yield {**page,"data":[sync_call(project,row) for row in page["data"]]}
