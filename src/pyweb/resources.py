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
        from itertools import islice
        maximum=min(meta['per_page'],max(0,meta['total']-(meta['page']-1)*meta['per_page']))
        rows=list(islice(result['data'],maximum+1))
        if len(rows)>maximum:raise ValueError('Invalid page size')
        data=[cls.item(value) for value in rows]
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

    @classmethod
    def filter_collection(cls,values,predicate,*,limit=1000):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected predicate')
        return {'data':[row for row in cls.bounded_collection(values,limit=limit)['data'] if sync_call(predicate,dict(row)) is True]}

    @classmethod
    def sort_collection(cls,values,field,*,descending=False,limit=1000):
        if type(descending) is not bool or not isinstance(field,str): raise ValueError('Invalid sort policy')
        return {'data':sorted(cls.bounded_collection(values,limit=limit)['data'],key=lambda row:row[field],reverse=descending)}

    @classmethod
    def distinct_field_values(cls,values,field,*,limit=1000):
        return list(dict.fromkeys(row[field] for row in cls.bounded_collection(values,limit=limit)['data']))

    @classmethod
    def count_by_field(cls,values,field,*,limit=1000):
        from collections import Counter
        return dict(Counter(row[field] for row in cls.bounded_collection(values,limit=limit)['data']))

    @classmethod
    def first_resource(cls,values,*,default=None):
        sentinel=object();value=next(iter(values),sentinel)
        return {'data':default if value is sentinel else cls.item(value)}

    @classmethod
    def sole_resource(cls,values):
        from itertools import islice
        selected=list(islice(values,2))
        if len(selected)!=1: raise ValueError('Expected exactly one resource')
        return cls.one(selected[0])

    @classmethod
    def collection_without_fields(cls,values,fields,*,limit=1000):
        if not isinstance(fields,(tuple,list)) or any(not isinstance(f,str) for f in fields): raise ValueError('Invalid fields')
        items=cls.bounded_collection(values,limit=limit)['data']
        if any(not set(fields)<=row.keys() for row in items): raise ValueError('Unknown public field')
        return {'data':[{k:v for k,v in row.items() if k not in fields} for row in items]}

    @classmethod
    def collection_with_links(cls,values,links,*,limit=1000):
        if not isinstance(links,Mapping) or any(not isinstance(k,str) or v is not None and not isinstance(v,str) for k,v in links.items()): raise ValueError('Invalid links')
        return {**cls.bounded_collection(values,limit=limit),'links':dict(links)}

    @classmethod
    def collection_json_bytes(cls,values,*,limit=1000,maximum_bytes=1048576):
        from .json_serialization import dumps
        if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError('Invalid byte budget')
        raw=dumps(cls.bounded_collection(values,limit=limit)).encode('utf-8')
        if len(raw)>maximum_bytes: raise ValueError('Resource exceeds byte budget')
        return raw

    @classmethod
    def resource_field_exists(cls,value,field):
        return isinstance(field,str) and field in cls.item(value)


    @classmethod
    def require_fields(cls, value, fields):
        row = cls.item(value)
        from itertools import islice
        if isinstance(fields,(str,bytes)):raise ValueError('Invalid field inventory')
        fields=tuple(islice(fields,len(row)+1))
        if len(fields)>len(row) or any(not isinstance(k,str) or k not in row for k in fields) or len(set(fields))!=len(fields):
            raise ValueError("Missing or duplicate public field")
        return {k: row[k] for k in fields}

    @classmethod
    def authorized_item(cls, value, authorize):
        from .orm_tools import sync_call
        row = cls.item(value)
        if not callable(authorize):
            raise TypeError("Expected authorizer")
        return {k:v for k,v in row.items() if sync_call(authorize,k,v) is True}

    @classmethod
    def authorized_collection(cls, values, authorize, *, limit=1000):
        from .orm_tools import sync_call
        if not callable(authorize):
            raise TypeError("Expected authorizer")
        return {"data":[r for r in cls.bounded_collection(values,limit=limit)["data"] if sync_call(authorize,dict(r)) is True]}

    @classmethod
    def collection_slice(cls, values, start, stop, *, limit=1000):
        if type(start) is not int or type(stop) is not int or not 0 <= start <= stop:
            raise ValueError("Invalid slice")
        return {"data":cls.bounded_collection(values,limit=limit)["data"][start:stop]}

    @classmethod
    def unique_collection(cls, values, field, *, limit=1000):
        rows=cls.bounded_collection(values,limit=limit)["data"]
        seen=set()
        for row in rows:
            key=row[field]
            if type(key) not in (str,int) or key in seen:
                raise ValueError("Invalid or duplicate identity")
            seen.add(key)
        return {"data":rows}

    @classmethod
    def partition_collection(cls, values, predicate, *, limit=1000):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        yes,no=[],[]
        for row in cls.bounded_collection(values,limit=limit)["data"]:
            result=sync_call(predicate,dict(row))
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate")
            (yes if result else no).append(row)
        return {"accepted":yes,"rejected":no}

    @classmethod
    def strict_page(cls, result):
        payload=cls.from_page(result)
        meta=payload["meta"]
        expected=min(meta["per_page"],max(0,meta["total"]-(meta["page"]-1)*meta["per_page"]))
        if len(payload["data"])!=expected:
            raise ValueError("Incomplete page")
        return payload

    @classmethod
    def bounded_ndjson(cls, values, *, limit=1000, maximum_bytes=1048576):
        """Yield independently validated rows; later failures may truncate a stream."""
        from .json_serialization import dumps
        from itertools import islice
        if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216:
            raise ValueError("Invalid byte budget")
        if type(limit) is not int or not 1<=limit<=1000:
            raise ValueError("Invalid collection limit")
        total=0
        for index,value in enumerate(islice(values,limit+1)):
            if index==limit:
                raise ValueError("Resource collection exceeds limit")
            raw=(dumps(cls.item(value))+"\n").encode("utf-8")
            total+=len(raw)
            if total>maximum_bytes:
                raise ValueError("NDJSON exceeds byte budget")
            yield raw

    @classmethod
    def collection_summary(cls, values, field, *, limit=1000):
        rows=cls.bounded_collection(values,limit=limit)["data"]
        from collections import Counter
        counts=Counter(row[field] for row in rows)
        return {"count":len(rows),"distinct":len(counts),"frequencies":dict(counts)}

    @classmethod
    def index_selection(cls, values, indices, *, limit=1000):
        rows=cls.bounded_collection(values,limit=limit)["data"]
        if not isinstance(indices,(list,tuple)) or len(indices)>limit or any(type(i) is not int or not 0<=i<len(rows) for i in indices):
            raise ValueError("Invalid resource indices")
        return {"data":[rows[i] for i in indices]}
