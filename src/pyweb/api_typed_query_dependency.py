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
