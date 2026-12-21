"""Explicit, schema-driven JSON resources for HTTP APIs."""
from collections.abc import Mapping
from pydantic import BaseModel, RootModel


class Resource:
    """Subclass and declare a Pydantic schema with public response fields only."""
    schema: type[BaseModel]

    @classmethod
    def item(cls, value):
        schema = cls.schema
        if not isinstance(schema, type) or not issubclass(schema, BaseModel) or issubclass(schema, RootModel):
            raise TypeError('Resource schema must be a named-field Pydantic model')
        # Validate from attributes for ORM instances; never dump the input object.
        model = schema.model_validate(value, from_attributes=True)
        # Even if the validated value is a subclass, only declared fields may leave the API.
        return model.model_dump(mode='json', include=set(schema.model_fields), by_alias=True, serialize_as_any=False)

    @classmethod
    def one(cls, value):
        return {'data': cls.item(value)}

    @classmethod
    def collection(cls, values):
        return {'data': [cls.item(value) for value in values]}

    @classmethod
    def paginated(cls, query, *, page=1, per_page=20):
        result = query.page(page=page, per_page=per_page)
        return cls.from_page(result)

    @classmethod
    def from_page(cls, result: Mapping):
        fields = ('total', 'page', 'per_page', 'last_page')
        meta = {name: result[name] for name in fields}
        if any(type(value) is not int for value in meta.values()):
            raise ValueError('Pagination metadata must be integers')
        if meta['total'] < 0 or meta['page'] < 1 or not 1 <= meta['per_page'] <= 100:
            raise ValueError('Invalid pagination metadata')
        if meta['last_page'] != (meta['total'] + meta['per_page'] - 1) // meta['per_page']:
            raise ValueError('Invalid last page')
        data = [cls.item(value) for value in result['data']]
        if len(data) > meta['per_page'] or len(data) > max(0, meta['total'] - (meta['page'] - 1) * meta['per_page']):
            raise ValueError('Invalid page size')
        return {'data': data, 'meta': meta}

    @classmethod
    def one_or_null(cls,value):
        return {'data':None if value is None else cls.item(value)}

    @classmethod
    def keyed_collection(cls,values):
        if not isinstance(values,Mapping) or any(not isinstance(k,str) for k in values): raise TypeError('Expected named resources')
        return {'data':{key:cls.item(value) for key,value in values.items()}}

    @classmethod
    def bounded_collection(cls,values,*,limit=100):
        from itertools import islice
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid collection limit')
        selected=list(islice(values,limit+1))
        if len(selected)>limit: raise ValueError('Resource collection exceeds limit')
        return cls.collection(selected)

    @classmethod
    def one_with_meta(cls,value,*,meta):
        if not isinstance(meta,Mapping): raise TypeError('Expected metadata')
        from copy import deepcopy
        return {**cls.one(value),'meta':deepcopy(dict(meta))}

    @classmethod
    def collection_with_meta(cls,values,*,meta):
        if not isinstance(meta,Mapping): raise TypeError('Expected metadata')
        from copy import deepcopy
        return {**cls.collection(values),'meta':deepcopy(dict(meta))}

    @classmethod
    def sparse_item(cls,value,fields):
        if not isinstance(fields,(list,tuple)) or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields): raise ValueError('Invalid field selection')
        item=cls.item(value)
        if not set(fields)<=set(item): raise ValueError('Unknown public field')
        return {key:item[key] for key in fields}

    @classmethod
    def sparse_collection(cls,values,fields):
        return {'data':[cls.sparse_item(value,fields) for value in values]}

    @classmethod
    def collection_counted(cls,values):
        result=cls.collection(values)
        result['meta']={'count':len(result['data'])}
        return result

    @classmethod
    def from_simple_page(cls,result):
        if not isinstance(result,Mapping) or type(result.get('page')) is not int or result['page']<1 or type(result.get('per_page')) is not int or not 1<=result['per_page']<=100 or type(result.get('has_more')) is not bool: raise ValueError('Invalid simple page')
        data=cls.bounded_collection(result['data'],limit=result['per_page'])['data']
        return {'data':data,'meta':{k:result[k] for k in ('page','per_page','has_more')}}

    @classmethod
    def ndjson(cls,values):
        from .json_serialization import dumps
        for value in values: yield dumps(cls.item(value))+'\n'

    @classmethod
    def from_cursor_page(cls,result):
        if not isinstance(result,Mapping) or type(result.get('has_more')) is not bool or type(result.get('per_page')) is not int or not 1<=result['per_page']<=100: raise ValueError('Invalid cursor page')
        cursor=result.get('next_cursor')
        if result['has_more']!=(isinstance(cursor,str) and bool(cursor)) or cursor is not None and (not isinstance(cursor,str) or len(cursor)>4096): raise ValueError('Invalid cursor')
        return {**cls.bounded_collection(result['data'],limit=result['per_page']),'meta':{'per_page':result['per_page'],'has_more':result['has_more'],'next_cursor':cursor}}

    @classmethod
    def cursor_paginated(cls,paginator,model,session,*filters,**options):
        return cls.from_cursor_page(paginator.page(model,session,*filters,**options))

    @classmethod
    def public_fields(cls,value):
        return tuple(cls.item(value))

    @classmethod
    def without_fields(cls,value,fields):
        data=cls.item(value)
        if not isinstance(fields,(list,tuple)) or any(k not in data for k in fields): raise ValueError('Unknown public field')
        return {k:v for k,v in data.items() if k not in fields}

    @classmethod
    def key_by(cls,values,field):
        result={}
        for value in cls.bounded_collection(values,limit=1000)['data']:
            key=value[field]
            if type(key) not in (str,int) or str(key) in result: raise ValueError('Invalid or duplicate key')
            result[str(key)]=value
        return {'data':result}

    @classmethod
    def group_by(cls,values,field):
        result={}
        for value in cls.bounded_collection(values,limit=1000)['data']:
            key=value[field]
            if not isinstance(key,str): raise ValueError('Expected string group field')
            result.setdefault(key,[]).append(value)
        return {'data':result}

    @classmethod
    def pluck(cls,values,field):
        return [value[field] for value in cls.bounded_collection(values,limit=1000)['data']]

    @classmethod
    def json_bytes(cls,value):
        from .json_serialization import dumps
        return dumps(cls.one(value)).encode('utf-8')

    @classmethod
    def collection_chunks(cls,values,*,size=100):
        from itertools import islice
        if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid chunk size')
        iterator=iter(values)
        while batch:=list(islice(iterator,size)): yield cls.collection(batch)

    @classmethod
    def one_with_links(cls,value,links):
        if not isinstance(links,Mapping) or any(not isinstance(k,str) or v is not None and not isinstance(v,str) for k,v in links.items()): raise ValueError('Invalid links')
        return {**cls.one(value),'links':dict(links)}
