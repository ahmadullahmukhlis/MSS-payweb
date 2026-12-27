"""Parse sparse API fieldsets, enforce allowlists, combine defaults, apply aliases and authorize individual model fields."""

from .model_serialization import resource_dict

from .orm_tools import sync_call


def parse_fields(raw, allowed):
    if not isinstance(raw, str) or len(raw) > 4096 or isinstance(allowed, str):
        raise ValueError("Invalid fieldset")
    fields = tuple(key.strip() for key in raw.split(","))
    if len(fields) > 100 or len(set(fields)) != len(fields) or not all(fields) or not set(fields) <= set(allowed):
        raise ValueError("Unsupported fieldset")
    return fields


def effective_fields(raw, *, allowed, defaults, required=()):
    if isinstance(defaults, str) or isinstance(required, str):
        raise ValueError("Expected field lists")
    allowed = tuple(allowed)
    requested = parse_fields(raw if raw is not None else ",".join(defaults), allowed)
    return parse_fields(",".join(dict.fromkeys((*required, *requested))), allowed)


def alias_fields(row, fields, aliases):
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
    visible = resource_dict(row, fields=fields)
    return {k: v for k, v in visible.items() if sync_call(authorize, actor, row, k) is True}


def fieldset_document(row, raw, *, allowed, defaults, required=(), aliases=None):
    fields = effective_fields(raw, allowed=allowed, defaults=defaults, required=required)
    return {"data": alias_fields(row, fields, aliases or {})}
