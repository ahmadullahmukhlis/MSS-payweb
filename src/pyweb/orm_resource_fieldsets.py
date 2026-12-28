"""Parse sparse API fieldsets, enforce allowlists, combine defaults, apply aliases and authorize individual model fields."""

from .model_serialization import resource_dict

from .orm_tools import sync_call
from collections.abc import Mapping
from itertools import islice
from sqlalchemy import inspect

def _names(values,maximum=100):
    if isinstance(values,(str,bytes,Mapping)):raise ValueError("Invalid field inventory")
    try:rows=tuple(islice(iter(values),maximum+1))
    except TypeError:raise ValueError("Invalid field inventory") from None
    if len(rows)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=128 or not k.isprintable() or not k.strip() or "," in k for k in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid field inventory")
    return rows

def _aliases(aliases):
    if not isinstance(aliases,Mapping) or len(aliases)>100:raise ValueError("Invalid aliases")
    rows=dict(aliases)
    _names(rows.keys());_names(rows.values())
    if any(k in ("__proto__","constructor","prototype") for k in rows.values()):raise ValueError("Invalid alias")
    return rows


def parse_fields(raw, allowed):
    if not isinstance(raw,str) or len(raw)>4096:raise ValueError("Invalid fieldset")
    allowed=_names(allowed,1000)
    fields = _names(tuple(key.strip() for key in raw.split(",")))
    if len(fields) > 100 or len(set(fields)) != len(fields) or not all(fields) or not set(fields) <= set(allowed):
        raise ValueError("Unsupported fieldset")
    return fields


def effective_fields(raw, *, allowed, defaults, required=()):
    defaults=_names(defaults);required=_names(required)
    allowed=_names(allowed,1000)
    requested = parse_fields(raw if raw is not None else ",".join(defaults), allowed)
    return parse_fields(",".join(dict.fromkeys((*required, *requested))), allowed)


def alias_fields(row, fields, aliases):
    fields=_names(fields);aliases=_aliases(aliases)
    if not set(aliases)<=set(fields):raise ValueError("Unknown alias field")
    hidden=set(getattr(row,"__hidden__",()))|{"password_hash","digest","secret"}
    if any(k in hidden for k in aliases.values()):raise ValueError("Protected alias")
    data = resource_dict(row, fields=fields)
    result = {}
    for key, value in data.items():
        alias = aliases.get(key, key)
        if not isinstance(alias, str) or not alias or alias in result:
            raise ValueError("Invalid alias")
        result[alias] = value
    return result


def authorized_fields(row, fields, *, actor, authorize):
    if actor is None or not callable(authorize):
        raise PermissionError("Missing policy context")
    fields=_names(fields)
    if not set(fields)<=set(inspect(row).mapper.column_attrs.keys()):raise ValueError("Unknown mapped field")
    hidden=set(getattr(row,"__hidden__",()))|{"password_hash","digest","secret"}
    visible=tuple(k for k in fields if k not in hidden and sync_call(authorize,actor,row,k) is True)
    return resource_dict(row,fields=visible)


def fieldset_document(row, raw, *, allowed, defaults, required=(), aliases=None):
    fields = effective_fields(raw, allowed=allowed, defaults=defaults, required=required)
    return {"data": alias_fields(row, fields, aliases or {})}

def authorized_fieldset_document(row,raw,*,allowed,defaults,required=(),aliases=None,actor,authorize):
    fields=effective_fields(raw,allowed=allowed,defaults=defaults,required=required)
    aliases=_aliases({} if aliases is None else aliases)
    if not set(aliases)<=set(fields):raise ValueError("Unknown alias field")
    data=authorized_fields(row,fields,actor=actor,authorize=authorize)
    required=_names(required)
    if not set(required)<=data.keys():raise PermissionError("Required field denied")
    hidden=set(getattr(row,"__hidden__",()))|{"password_hash","digest","secret"}
    result={}
    for key,value in data.items():
        alias=aliases.get(key,key)
        if alias in result or alias in hidden:raise ValueError("Invalid alias")
        result[alias]=value
    return {"data":result}
