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
