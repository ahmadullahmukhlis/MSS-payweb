"""Explicit field contracts for generated DataTable/CRUD endpoints."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import inspect, or_
from pydantic import BaseModel

def invalid(message):
    raise HTTPException(422,message)

@dataclass(frozen=True)
class TableContract:
    fields: tuple = ("id","name")
    writable: tuple = ("name",)
    searchable: tuple = ("name",)
    sortable: tuple = ("id","name")
    filters: tuple = (("id","integer"),("name","contains"))
    def __post_init__(self):
        for names in (self.fields,self.writable,self.searchable,self.sortable):
            if not isinstance(names,tuple) or len(names)>64 or len(set(names))!=len(names) or any(not isinstance(n,str) or not n.isidentifier() or n.startswith("_") for n in names):
                raise ValueError("Invalid field contract")
        if "id" not in self.fields or "id" in self.writable or not set(self.writable+self.searchable+self.sortable)<=set(self.fields):
            raise ValueError("Invalid field exposure")
        if not isinstance(self.filters,tuple) or len(self.filters)>64:raise ValueError("Invalid filters")
        keys=set()
        for key,kind in self.filters:
            if key not in self.fields or key in keys or kind not in {"contains","exact","integer","decimal","boolean","date","uuid","integer_range","decimal_range","date_range"}:raise ValueError("Invalid filter contract")
            keys.add(key)
    def check_model(self,model,store_schema,update_schema):
        mapper=inspect(model)
        if len(mapper.primary_key)!=1 or mapper.primary_key[0].key!="id" or mapper.primary_key[0].type.python_type is not int:
            raise ValueError("Generated resource requires integer id")
        if not set(self.fields)<=set(mapper.column_attrs.keys()):
            raise ValueError("Only explicit mapped scalar fields may be exposed")
        for schema in (store_schema,update_schema):
            if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not set(schema.model_fields)<=set(self.writable):
                raise ValueError("Mutation schema exposes unapproved fields")
        for key in self.searchable:
            if mapper.column_attrs[key].columns[0].type.python_type is not str:raise ValueError("Search requires text columns")
        for key,kind in self.filters:
            expected={"contains":str,"exact":str,"integer":int,"decimal":Decimal,"boolean":bool,"date":date,"uuid":UUID,"integer_range":int,"decimal_range":Decimal,"date_range":date}[kind]
            if mapper.column_attrs[key].columns[0].type.python_type is not expected:raise ValueError("Filter type does not match mapped column")
    def serialize(self,row):
        return {key:getattr(row,key) for key in self.fields}
    def values(self,payload,*,creating):
        values=payload.model_dump(exclude_unset=not creating)
        if not set(values)<=set(self.writable):invalid("Invalid mutation fields")
        return values
    def list(self,query,params):
        filter_types=dict(self.filters)
        allowed={"page","page_size","search","sort","direction"}|{"filter_"+key for key in filter_types}
        if any(key not in allowed or len(params.getlist(key))!=1 for key in params):invalid("Invalid table query parameters")
        try:
            page=int(params.get("page","1"));size=int(params.get("page_size","100"))
            if not 1<=page<=1000000 or not 1<=size<=100:raise ValueError()
        except ValueError:invalid("Invalid pagination")
        sort=params.get("sort") or "id";direction=params.get("direction","asc")
        if (sort!="id" and sort not in self.sortable) or direction not in {"asc","desc"}:invalid("Invalid sort")
        search=params.get("search","")
        if len(search)>256:invalid("Search exceeds 256 characters")
        if search:
            if not self.searchable:invalid("Search is not enabled")
            query=query.filter(or_(*(getattr(query.model,key).icontains(search,autoescape=True) for key in self.searchable)))
        for key,kind in filter_types.items():
            raw=params.get("filter_"+key)
            if raw is None or raw=="":continue
            if len(raw)>256:invalid("Filter exceeds 256 characters")
            if kind.endswith("_range"):
                parts=raw.split("..")
                if len(parts)!=2 or not any(parts):invalid("Invalid range: "+key)
                try:
                    def parse_bound(part):
                        if not part:return None
                        if kind=="date_range":return date.fromisoformat(part)
                        if kind=="integer_range":
                            value=int(part)
                            if not -(2**63)<=value<2**63:raise ValueError()
                            return value
                        value=Decimal(part)
                        if not value.is_finite() or abs(value.adjusted())>100:raise ValueError()
                        return value
                    lower,upper=map(parse_bound,parts)
                    if lower is not None and upper is not None and lower>upper:raise ValueError()
                except (ValueError,InvalidOperation,OverflowError):invalid("Invalid range: "+key)
                column=getattr(query.model,key)
                if lower is not None:query=query.filter(column>=lower)
                if upper is not None:query=query.filter(column<=upper)
                continue
            if kind=="contains":
                query=query.where_contains(key,raw,insensitive=True);continue
            try:
                if kind=="integer":
                    value=int(raw)
                    if not -(2**63)<=value<2**63:raise ValueError()
                elif kind=="decimal":
                    value=Decimal(raw)
                    if not value.is_finite() or abs(value.adjusted())>100:raise ValueError()
                elif kind=="boolean":
                    if raw not in ("true","false"):raise ValueError()
                    value=raw=="true"
                elif kind=="date":value=date.fromisoformat(raw)
                elif kind=="uuid":value=UUID(raw)
                else:value=raw
            except (ValueError,InvalidOperation,OverflowError):invalid("Invalid filter: "+key)
            query=query.where(key,value)
        query=query.reorder(sort,descending=direction=="desc")
        if sort!="id":query=query.order_by("id")
        result=query.page(page,size)
        return {"data":[self.serialize(row) for row in result["data"]],"total":result["total"],"page":page,"page_size":size,"last_page":result["last_page"]}
