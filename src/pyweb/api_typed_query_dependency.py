"""Explicit query conversion with no implicit last-value wins."""
from dataclasses import dataclass
from fastapi import Request, HTTPException
from .api_request_query_allowlist import query_policy

@dataclass(frozen=True)
class QueryField:
    convert: object = str
    required: bool = False
    repeatable: bool = False
    max_bytes: int = 256
    allow_blank: bool = False

def typed_query(fields, *, maximum_pairs=100):
    fields = dict(fields)
    if type(maximum_pairs) is not int or not 1 <= maximum_pairs <= 1000 or len(fields)>maximum_pairs:
        raise ValueError("Invalid query policy")
    for key, rule in fields.items():
        if not isinstance(key,str) or not key or not isinstance(rule,QueryField) or not callable(rule.convert):
            raise ValueError("Invalid query field")
        if type(rule.max_bytes) is not int or not 1 <= rule.max_bytes <= 8192:
            raise ValueError("Invalid query field budget")
        if any(type(x) is not bool for x in (rule.required,rule.repeatable,rule.allow_blank)):
            raise ValueError("Invalid query flags")
    guard = query_policy(allowed=fields,repeatable=[k for k,v in fields.items() if v.repeatable])
    async def dependency(request: Request):
        if len(request.scope.get("query_string",b"")) > 65536:
            raise HTTPException(400,"Query byte limit exceeded")
        params = await guard(request)
        if len(params.multi_items()) > maximum_pairs:
            raise HTTPException(400,"Too many query parameters")
        result = {}
        for key, rule in fields.items():
            raw = params.getlist(key)
            if not raw:
                if rule.required:
                    raise HTTPException(400,"Missing query parameter")
                continue
            try:
                if any(len(v.encode("utf-8"))>rule.max_bytes or (not rule.allow_blank and not v.strip()) for v in raw):
                    raise ValueError("Invalid value")
                values = [rule.convert(v) for v in raw]
            except (ValueError,TypeError,OverflowError):
                raise HTTPException(400,"Invalid query parameter") from None
            result[key] = values if rule.repeatable else values[0]
        return result
    return dependency

def query_integer(*,minimum=0,maximum=2147483647,required=False,repeatable=False):
    import re
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum: raise ValueError("Invalid integer bounds")
    def convert(value):
        if not re.fullmatch(r"-?[0-9]{1,12}",value) or not minimum<=int(value)<=maximum: raise ValueError("Invalid integer")
        return int(value)
    return QueryField(convert,required,repeatable,13)

def query_boolean(*,required=False,repeatable=False):
    def convert(value):
        if value not in ("true","false","1","0"): raise ValueError("Invalid boolean")
        return value in ("true","1")
    return QueryField(convert,required,repeatable,5)

def query_choice(choices,*,required=False,repeatable=False):
    if not isinstance(choices,(list,tuple,set,frozenset)) or not 1<=len(choices)<=100 or any(not isinstance(v,str) or not v for v in choices): raise ValueError("Invalid choices")
    choices=frozenset(choices)
    def convert(value):
        if value not in choices: raise ValueError("Invalid choice")
        return value
    return QueryField(convert,required,repeatable,max(len(v.encode("utf-8")) for v in choices))

def query_date(*,required=False,repeatable=False):
    from datetime import date
    import re
    def convert(value):
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value): raise ValueError("Invalid date")
        return date.fromisoformat(value)
    return QueryField(convert,required,repeatable,10)

def query_uuid(*,required=False,repeatable=False):
    from uuid import UUID
    def convert(value):
        parsed=UUID(value)
        if str(parsed)!=value.lower(): raise ValueError("Invalid UUID")
        return parsed
    return QueryField(convert,required,repeatable,36)

def query_text(*,maximum=256,required=False,repeatable=False,allow_blank=False):
    def convert(value):
        if any(ord(c)<32 or ord(c)==127 for c in value): raise ValueError("Invalid text")
        return value
    if type(maximum) is not int or not 1<=maximum<=8192: raise ValueError("Invalid text budget")
    return QueryField(convert,required,repeatable,maximum,allow_blank)

def query_schema_merge(*schemas):
    from collections.abc import Mapping
    if not 1<=len(schemas)<=32: raise ValueError("Invalid schema count")
    result={}
    for schema in schemas:
        if not isinstance(schema,Mapping) or result.keys() & schema.keys(): raise ValueError("Invalid or overlapping schema")
        result.update(schema)
    typed_query(result)
    return result

def query_schema_select(schema,names):
    if not isinstance(names,(list,tuple)) or len(names)>100: raise ValueError("Invalid field selection")
    schema=query_schema_merge(schema)
    return {k:schema[k] for k in dict.fromkeys(names)}

def query_schema_report(schema):
    return {k:{"required":v.required,"repeatable":v.repeatable,"max_bytes":v.max_bytes,"allow_blank":v.allow_blank} for k,v in query_schema_merge(schema).items()}

def typed_query_defaults(fields,defaults,*,maximum_pairs=100):
    from copy import deepcopy
    if not isinstance(defaults,dict) or not defaults.keys()<=fields.keys(): raise ValueError("Invalid defaults")
    if any(fields[k].required for k in defaults): raise ValueError("Required field cannot default")
    guard=typed_query(fields,maximum_pairs=maximum_pairs)
    frozen=deepcopy(defaults)
    async def dependency(request:Request):
        return {**deepcopy(frozen),**await guard(request)}
    return dependency

def query_decimal(*,minimum=None,maximum=None,places=2,required=False,repeatable=False):
    from decimal import Decimal
    import re
    if type(places) is not int or not 0<=places<=12:raise ValueError("Invalid scale")
    bounds=[None if v is None else Decimal(str(v)) for v in (minimum,maximum)]
    if any(v is not None and not v.is_finite() for v in bounds) or all(v is not None for v in bounds) and bounds[0]>bounds[1]:raise ValueError("Invalid bounds")
    def convert(value):
        if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?",value):raise ValueError("Invalid decimal")
        number=Decimal(value)
        if -number.as_tuple().exponent>places or bounds[0] is not None and number<bounds[0] or bounds[1] is not None and number>bounds[1]:raise ValueError("Decimal outside policy")
        return number
    return QueryField(convert,required,repeatable,32)

def query_datetime(*,required=False,repeatable=False):
    from datetime import datetime,timezone
    import re
    def convert(value):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})",value):raise ValueError("Invalid datetime")
        return datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)
    return QueryField(convert,required,repeatable,40)

def query_slug(*,maximum=80,required=False,repeatable=False):
    import re
    if type(maximum) is not int or not 1<=maximum<=256:raise ValueError("Invalid slug length")
    def convert(value):
        if len(value)>maximum or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",value):raise ValueError("Invalid slug")
        return value
    return QueryField(convert,required,repeatable,maximum)

def query_comma_list(item,*,maximum=20,required=False):
    if not isinstance(item,QueryField) or item.repeatable or type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid list policy")
    budget=min(8192,maximum*(item.max_bytes+1)-1)
    def convert(value):
        values=value.split(",")
        if len(values)>maximum or any(len(v.encode())>item.max_bytes or not v.strip() and not item.allow_blank for v in values):raise ValueError("Invalid list")
        return tuple(item.convert(v) for v in values)
    return QueryField(convert,required,False,budget)

def query_unique_values(values):
    if not isinstance(values,(list,tuple)) or len(values)!=len(set(values)):raise ValueError("Duplicate query values")
    return values

def query_validate_rules(values,rules):
    from .orm_tools import sync_call
    if not isinstance(rules,(list,tuple)) or len(rules)>100 or any(not callable(v) for v in rules):raise ValueError("Invalid query rules")
    for rule in rules:
        if sync_call(rule,dict(values)) is not True:raise HTTPException(400,"Query constraint failed")
    return values

def query_mutually_exclusive(*names):
    if len(names)<2 or len(set(names))!=len(names):raise ValueError("Invalid field set")
    return lambda values:sum(k in values for k in names)<=1

def query_requires(field,*dependencies):
    if not dependencies or field in dependencies:raise ValueError("Invalid dependency")
    return lambda values:field not in values or all(k in values for k in dependencies)

def query_ordered(first,last):
    return lambda values:first not in values or last not in values or values[first]<=values[last]

def typed_query_constrained(fields,rules,*,maximum_pairs=100):
    rules=tuple(rules)
    query_validate_rules({},()) 
    if len(rules)>100 or any(not callable(v) for v in rules):raise ValueError("Invalid query rules")
    guard=typed_query(fields,maximum_pairs=maximum_pairs)
    async def dependency(request:Request):
        return query_validate_rules(await guard(request),rules)
    return dependency
