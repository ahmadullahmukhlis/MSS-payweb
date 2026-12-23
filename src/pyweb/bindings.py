"""Explicit scoped route model and enum binding for FastAPI applications."""
import re
from enum import Enum
from uuid import UUID
from fastapi import Depends, HTTPException, Request
from sqlalchemy import inspect
from .database import Model


def _missing():
    return HTTPException(404,'Resource not found')


def _convert(raw,kind):
    if kind is int:
        if type(raw) is int:
            value=raw
        elif isinstance(raw,str) and re.fullmatch(r'-?[0-9]{1,19}',raw):
            value=int(raw)
        else:raise ValueError('Invalid integer key')
        if not -(2**63)<=value<2**63:raise ValueError('Integer key out of range')
        return value
    if kind is UUID:
        return raw if isinstance(raw,UUID) else UUID(raw)
    if kind is str:
        if not isinstance(raw,str) or not 1<=len(raw)<=1024 or any(ord(c)<32 for c in raw):
            raise ValueError('Invalid string key')
        return raw
    raise TypeError('Unsupported route key type')


def model_binding(db,model,parameter,*,current_user,scope,column=None,include_deleted=False):
    """Return a dependency. Scope(query,user,request) must restrict authorized rows."""
    if not isinstance(model,type) or not issubclass(model,Model):
        raise TypeError('Expected a PyWeb model')
    if not callable(current_user) or not callable(scope):
        raise TypeError('Authentication and explicit row scope required')
    if not isinstance(parameter,str) or not parameter.isidentifier():
        raise ValueError('Invalid route parameter')
    mapper=inspect(model)
    if column is None:
        if len(mapper.primary_key)!=1:
            raise ValueError('Composite keys require an explicit unique route column')
        column=mapper.get_property_by_column(mapper.primary_key[0]).key
    if column not in mapper.column_attrs:
        raise ValueError('Unknown mapped column')
    columns=mapper.column_attrs[column].columns
    if len(columns)!=1:
        raise ValueError('Expected a single-column route key')
    kind=columns[0].type.python_type
    if kind not in (int,str,UUID):
        raise TypeError('Unsupported route key type')
    if type(include_deleted) is not bool:
        raise TypeError('Expected boolean include_deleted')
    session_dependency=db.dependency

    def resolve(request:Request,session=Depends(session_dependency),user=Depends(current_user)):
        try:
            value=_convert(request.path_params.get(parameter),kind)
        except (ValueError,TypeError,AttributeError):
            raise _missing() from None
        query=model.query(session)
        if include_deleted:
            query=query.with_trashed()
        query=scope(query,user,request)
        # Apply key constraint after the scope and reject ambiguous natural keys.
        from .database import Query
        if not isinstance(query,Query) or query.model is not model or query.session is not session:
            raise TypeError('Scope must return the same model/session Query')
        rows=query.where(column,value).limit(2).get()
        if len(rows)!=1:
            raise _missing()
        return rows[0]
    return resolve


def enum_binding(enum,parameter):
    """Bind a string-valued Enum or return HTTP 404."""
    if not isinstance(enum,type) or not issubclass(enum,Enum) or not all(isinstance(v.value,str) for v in enum):
        raise TypeError('Expected a string-valued Enum')
    if not isinstance(parameter,str) or not parameter.isidentifier():
        raise ValueError('Invalid route parameter')

    def resolve(request:Request):
        raw=request.path_params.get(parameter)
        try:
            return enum(raw)
        except (ValueError,TypeError):
            raise _missing() from None
    return resolve


def parameter_binding(parameter,kind):
    if not isinstance(parameter,str) or not parameter.isidentifier() or kind not in (int,str,UUID):
        raise ValueError("Invalid route binding")
    def resolve(request:Request):
        try:
            return _convert(request.path_params.get(parameter),kind)
        except (ValueError,TypeError,AttributeError):
            raise _missing() from None
    return resolve

def integer_binding(parameter):
    return parameter_binding(parameter,int)

def uuid_binding(parameter):
    return parameter_binding(parameter,UUID)

def text_binding(parameter):
    return parameter_binding(parameter,str)

def bounded_integer_binding(parameter,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not -(2**63)<=minimum<=maximum<2**63:
        raise ValueError("Invalid integer bounds")
    binding=integer_binding(parameter)
    def resolve(request:Request):
        value=binding(request)
        if not minimum<=value<=maximum:
            raise _missing()
        return value
    return resolve

def choice_binding(parameter,choices):
    if not isinstance(choices,(tuple,list)) or not 1<=len(choices)<=100 or any(not isinstance(v,str) or not v for v in choices):
        raise ValueError("Invalid choices")
    binding=text_binding(parameter)
    allowed=frozenset(choices)
    def resolve(request:Request):
        value=binding(request)
        if value not in allowed:
            raise _missing()
        return value
    return resolve

def enum_values(enum):
    if not isinstance(enum,type) or not issubclass(enum,Enum) or any(not isinstance(v.value,str) for v in enum):
        raise TypeError("Expected string-valued enum")
    return tuple(v.value for v in enum)

def enum_catalog(enum):
    enum_values(enum)
    return {v.name:v.value for v in enum}

def mapped_key_names(model):
    if not isinstance(model,type) or not issubclass(model,Model):
        raise TypeError("Expected model")
    mapper=inspect(model)
    return tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key)

def route_binding_catalog(model):
    if not isinstance(model,type) or not issubclass(model,Model):
        raise TypeError("Expected model")
    result={}
    for attr in inspect(model).column_attrs:
        if len(attr.columns)==1:
            try:
                kind=attr.columns[0].type.python_type
            except NotImplementedError:
                continue
            if kind in (int,str,UUID):
                result[attr.key]=kind.__name__
    return result
