"""Opt-in widget updates on application-owned mapped records."""
import json
import re
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import inspect
from pydantic import ValidationError



def date_range(value):
    if not isinstance(value, dict) or set(value) != {"from", "to"}:
        raise ValueError("Expected date range")
    result = {}
    for key in ("from", "to"):
        raw = value[key]
        if not isinstance(raw, str):
            raise ValueError("Expected ISO date")
        result[key] = date.fromisoformat(raw).isoformat() if raw else ""
    if result["from"] and result["to"] and result["from"] > result["to"]:
        raise ValueError("Invalid date range")
    return result


def ordered_ids(value):
    if not isinstance(value, list) or len(value) > 1000:
        raise ValueError("Invalid order")
    if any(type(item) is not int or not 1 <= item < 2**63 for item in value):
        raise ValueError("Invalid ID")
    if len(set(value)) != len(value):
        raise ValueError("Duplicate ID")
    return value


def widget_router(db, model, *, path, current_user, scope, authorize, validators):
    """Mount a bounded single-field update API; caller supplies authorization and validators."""
    if not isinstance(path, str) or not re.fullmatch(r"/api/[a-z][a-z0-9_-]*", path):
        raise ValueError("Expected explicit API path")
    if not all(callable(fn) for fn in (current_user, scope, authorize)):
        raise TypeError("Authentication, scope and policy required")
    mapper = inspect(model)
    if len(mapper.primary_key) != 1 or mapper.primary_key[0].key != "id":
        raise ValueError("Expected single id primary key")
    if not isinstance(validators, dict) or not 1 <= len(validators) <= 32:
        raise ValueError("Expected explicit field validators")
    validators = dict(validators)
    for field, validator in validators.items():
        if not isinstance(field, str) or field == "id" or field.startswith("_") or field not in mapper.column_attrs or not callable(validator):
            raise ValueError("Invalid writable widget field")
    router = APIRouter(prefix=path)

    def record(session, user, request, identity):
        if user is None:
            raise HTTPException(401, "Authentication required")
        query = scope(model.query(session), user, request)
        from .database import Query
        if not isinstance(query, Query) or query.model is not model or query.session is not session:
            raise TypeError("Expected scoped model query")
        row = query.where_key(identity).first()
        if row is None:
            raise HTTPException(404, "Record not found")
        return row

    @router.put("/{identity}")
    def update(identity: int, payload: dict, request: Request, user=Depends(current_user), session=Depends(db.dependency)):
        row = record(session, user, request, identity)
        if len(payload) != 1:
            raise HTTPException(422, "Expected one widget field")
        field, value = next(iter(payload.items()))
        if field not in validators:
            raise HTTPException(422, "Unsupported widget field")
        if authorize(user, "update", row, field) is not True:
            raise HTTPException(403, "Access denied")
        try:
            if len(json.dumps(value, ensure_ascii=False, allow_nan=False).encode()) > 65536:
                raise ValueError("Widget value too large")
            checked = validators[field](value)
            if len(json.dumps(checked, ensure_ascii=False, allow_nan=False).encode()) > 65536:
                raise ValueError("Widget value too large")
        except (ValueError, TypeError, OverflowError, RecursionError, ValidationError):
            raise HTTPException(422, "Invalid widget value") from None
        setattr(row, field, checked)
        session.flush()
        record(session, user, request, identity)
        return {"id": identity, field: checked}

    return router
