"""JSON adapter for composite forms used by shared starter components."""
from copy import deepcopy
from math import isfinite

from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .form_composite import CompositeForm
from .form_typed_fields import _MISSING
from .http_json_body_strict import strict_json_dependency
from .orm_tools import sync_call

_PRIVATE = {"Cache-Control": "private, no-store"}


def _scalar(value, spec):
    if type(value) is str:
        text = value
    elif type(value) is bool:
        text = "true" if value else "false"
    elif type(value) is int:
        if value.bit_length() > 1024:
            raise ValueError("Integer exceeds form budget")
        text = str(value)
    elif type(value) is float and isfinite(value):
        text = str(value)
    else:
        raise ValueError("Expected scalar form value")
    if len(text) > 65536 or (not spec.allow_blank and not text.strip()):
        raise ValueError("Invalid form value")
    return sync_call(spec.parser, text)


def _contract_tree(schema):
    tree = {}
    for name, path in schema.paths.items():
        parent = tree
        for part in path[:-1]:
            parent = parent.setdefault(part, {})
        parent[path[-1]] = schema.fields[name]
    return tree


def _parse(value, tree, count):
    if not isinstance(value, dict) or not value.keys() <= tree.keys():
        raise ValueError("Unexpected JSON form field")
    result = {}
    for key, spec in tree.items():
        if isinstance(spec, dict):
            result[key] = _parse(value.get(key, {}), spec, count)
            if key not in value and not result[key]:
                del result[key]
            continue
        if key not in value:
            if spec.required:
                raise ValueError("Required form field missing")
            if spec.default is not _MISSING:
                result[key] = deepcopy(spec.default)
            continue
        raw = value[key]
        if spec.multiple:
            if not isinstance(raw, list) or len(raw) > spec.maximum or (spec.required and not raw):
                raise ValueError("Invalid repeated field")
            count(max(1, len(raw)))
            result[key] = [_scalar(item, spec) for item in raw]
        else:
            count(1)
            result[key] = _scalar(raw, spec)
    return result


class JsonCompositeForm:
    """Apply the same declared text parsers to JSON scalar values.

    Booleans are normalized as true/false; decimals requiring exact precision
    should be submitted as strings. Explicit JSON null is not accepted.
    """

    def __init__(self, contract):
        if not isinstance(contract, CompositeForm):
            raise TypeError("Expected CompositeForm")
        self.contract = contract
        self.normal = _contract_tree(contract.normal) if contract.normal else {}
        self.groups = {name: _contract_tree(group) for name, group in contract.repeaters.items()}

    def decode(self, value):
        if not isinstance(value, dict) or not value.keys() <= (self.normal.keys() | self.groups.keys()):
            raise ValueError("Unexpected JSON form root")
        total_pairs = 0
        def count(amount):
            nonlocal total_pairs
            total_pairs += amount
            if total_pairs > self.contract.maximum_pairs:
                raise ValueError("Form field budget exceeded")
        ordinary = {key: item for key, item in value.items() if key in self.normal}
        result = _parse(ordinary, self.normal, count)
        total_rows = 0
        for name, group in self.contract.repeaters.items():
            rows = value.get(name, [])
            if not isinstance(rows, list) or not group.minimum_rows <= len(rows) <= group.maximum_rows:
                raise ValueError("Invalid repeater row count")
            total_rows += len(rows)
            if total_rows > self.contract.maximum_rows:
                raise ValueError("Composite row budget exceeded")
            parsed = []
            for row in rows:
                row_pairs = 0
                def row_count(amount):
                    nonlocal row_pairs
                    row_pairs += amount
                    if row_pairs > group.max_pairs_per_row:
                        raise ValueError("Row field budget exceeded")
                    count(amount)
                parsed.append(_parse(row, self.groups[name], row_count))
            group._unique(parsed)
            result[name] = parsed
        for rule in self.contract.rules:
            if sync_call(rule, deepcopy(result)) is not True:
                raise ValueError("Composite form rule failed")
        return result

    def dependency(self, current_user, authorize, **intake):
        if not callable(current_user) or not callable(authorize):
            raise TypeError("Authentication and authorization required")
        read = strict_json_dependency(**intake)
        async def resolve(request: Request, user=Depends(current_user)):
            if user is None or await run_in_threadpool(sync_call, authorize, user, request) is not True:
                raise HTTPException(403, "Forbidden", headers=_PRIVATE)
            value = await read(request)
            try:
                return await run_in_threadpool(self.decode, value)
            except (ValueError, OverflowError, TypeError):
                raise HTTPException(422, "Form validation failed", headers=_PRIVATE) from None
        return resolve


    def async_policy_dependency(self,current_user,authorize,**intake):
        """Run awaitable policy checks before reading any JSON form fields."""
        from inspect import isawaitable,iscoroutinefunction
        if not callable(current_user) or not callable(authorize):
            raise TypeError("Authentication and authorization required")
        read=strict_json_dependency(**intake)
        async def resolve(request:Request,user=Depends(current_user)):
            if user is None:raise HTTPException(403,"Forbidden",headers=_PRIVATE)
            if iscoroutinefunction(authorize):
                allowed=await authorize(user,request)
            else:
                allowed=await run_in_threadpool(authorize,user,request)
                if isawaitable(allowed):allowed=await allowed
            if allowed is not True:raise HTTPException(403,"Forbidden",headers=_PRIVATE)
            value=await read(request)
            try:return await run_in_threadpool(self.decode,value)
            except (ValueError,OverflowError,TypeError):
                raise HTTPException(422,"Form validation failed",headers=_PRIVATE) from None
        return resolve
