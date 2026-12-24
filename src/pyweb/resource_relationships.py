"""Explicit, scoped foreign-key selectors for resource forms and filters."""
from dataclasses import dataclass
from fastapi import HTTPException
from sqlalchemy import inspect
from .database import Model, Query

@dataclass(frozen=True)
class RelationshipField:
    model: type
    label: str
    scope: object

    def check(self, parent, key):
        if not isinstance(self.model,type) or not issubclass(self.model,Model) or not callable(self.scope):
            raise ValueError("Related model and scope required")
        target=inspect(self.model)
        if len(target.primary_key)!=1 or target.primary_key[0].key!="id" or target.primary_key[0].type.python_type is not int:
            raise ValueError("Related model requires integer id")
        if self.label not in target.column_attrs or target.column_attrs[self.label].columns[0].type.python_type is not str:
            raise ValueError("Expected explicit text label")
        column=inspect(parent).column_attrs[key].columns[0]
        if not any(fk.column is target.primary_key[0] for fk in column.foreign_keys):
            raise ValueError("Expected matching foreign key")

    def query(self, session, user, request):
        q=self.scope(self.model.query(session),user,request)
        if not isinstance(q,Query) or q.model is not self.model or q.session is not session:
            raise TypeError("Expected scoped related query")
        return q

    def options(self, session, user, request):
        result=self.query(session,user,request).reorder("id").page(1,100)
        return [{"value":row.id,"label":str(getattr(row,self.label))} for row in result["data"]]

    def lookup(self, session, user, request, *, search="", page=1, size=25, selected=None):
        if not isinstance(search,str) or len(search)>256 or not 1<=page<=1000000 or not 1<=size<=100:
            raise HTTPException(422,"Invalid relationship lookup")
        query=self.query(session,user,request)
        def option(row):return {"value":str(row.id),"label":str(getattr(row,self.label))}
        chosen=None
        if selected is not None:
            if not 0<selected<2**63:raise HTTPException(422,"Invalid selected record")
            row=query.where_key(selected).first()
            if row is not None:chosen=option(row)
        if search:query=query.where_contains(self.label,search,insensitive=True)
        result=query.reorder("id").page(page,size)
        return {"data":[option(row) for row in result["data"]],"total":result["total"],"page":page,"page_size":size,"selected":chosen}

    def validate(self, key, value, session, user, request):
        if value is None:return
        try:
            if isinstance(value,bool):raise ValueError()
            identity=int(value)
            if str(identity)!=str(value) or not 0<identity<2**63:raise ValueError()
        except (ValueError,TypeError,OverflowError):
            raise HTTPException(422,{"field":key,"message":"Invalid related record"})
        if self.query(session,user,request).where_key(identity).first() is None:
            raise HTTPException(422,detail=[{"loc":["body",key],"msg":"Related record is unavailable","type":"value_error"}])
