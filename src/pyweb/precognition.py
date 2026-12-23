"""Side-effect-free validation previews using the same rules as final submissions."""
import inspect
import json
import math
import re
from collections.abc import Mapping
from itertools import islice
from fastapi import APIRouter, Depends, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .validation import Validator, ValidationError

NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,79}\Z')
SAFE = {'Cache-Control': 'no-store', 'Vary': 'Precognition, Precognition-Validate-Only', 'Precognition': 'true'}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _invalid(value):
    raise ValueError('Invalid JSON number')


def _finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('Invalid JSON number')
    return number


async def _authorized(callback, user, request):
    if inspect.iscoroutinefunction(callback):
        result = await callback(user, request)
    else:
        result = await run_in_threadpool(callback, user, request)
        if inspect.isawaitable(result):
            result = await result
    return result is True


class LiveForm:
    def __init__(self, schema):
        if not isinstance(schema, Mapping):
            raise TypeError('Expected form schema mapping')
        if not 1 <= len(schema) <= 100 or any(not isinstance(key, str) or not NAME.fullmatch(key) for key in schema):
            raise ValueError('Expected named form fields')
        self.schema = {}
        for key, rules in schema.items():
            if not isinstance(rules, str):
                rules = tuple(islice(rules, 101))
                if len(rules) > 100:
                    raise ValueError('Too many rules for field')
            self.schema[key] = rules
        self.validator = Validator(self.schema, reject_unknown=True)

    def validate(self, data):
        return self.validator.validate(data)

    def validate_http(self, data):
        return self.validator.validate_http(data)

    def preview(self, data, fields):
        if not isinstance(data, dict) or any(key not in self.schema for key in data):
            raise ValidationError({'_payload': ['Unexpected form data.']})
        if not fields or len(fields) > len(self.schema) or len(set(fields)) != len(fields) or any(key not in self.schema for key in fields):
            raise ValueError('Invalid preview field selection')
        # Validate selected fields only; cross-field rules can still inspect submitted siblings.
        Validator({key: self.schema[key] for key in fields}).validate(data)

    def router(self, current_user, authorize, *, path='/validate', max_bytes=32768):
        if not callable(current_user) or not callable(authorize):
            raise TypeError('Authentication and authorization callbacks required')
        if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
            raise ValueError('Invalid body limit')
        router = APIRouter()

        @router.post(path, include_in_schema=False)
        async def check(request: Request, user=Depends(current_user)):
            if not await _authorized(authorize, user, request):
                raise HTTPException(403, 'Forbidden', headers=SAFE)
            headers = request.headers
            if headers.getlist('precognition') != ['true']:
                raise HTTPException(400, 'Preview header required', headers=SAFE)
            selected = headers.getlist('precognition-validate-only')
            if len(selected) != 1 or len(selected[0]) > 8192:
                raise HTTPException(400, 'Invalid field selection', headers=SAFE)
            fields = [key.strip() for key in selected[0].split(',')]
            if not fields or len(fields) > len(self.schema) or len(set(fields)) != len(fields) or any(key not in self.schema for key in fields):
                raise HTTPException(400, 'Invalid field selection', headers=SAFE)
            content_types = headers.getlist('content-type')
            if len(content_types) != 1 or content_types[0].split(';', 1)[0].strip().lower() != 'application/json':
                raise HTTPException(415, 'JSON body required', headers=SAFE)
            encodings = headers.getlist('content-encoding')
            if encodings and [value.strip().lower() for value in encodings] != ['identity']:
                raise HTTPException(415, 'Unsupported content encoding', headers=SAFE)
            lengths = headers.getlist('content-length')
            if lengths:
                if len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,20}', lengths[0]):
                    raise HTTPException(400, 'Invalid content length', headers=SAFE)
                if int(lengths[0]) > max_bytes:
                    raise HTTPException(413, 'Preview body too large', headers=SAFE)
            raw = bytearray()
            async for chunk in request.stream():
                if len(raw) + len(chunk) > max_bytes:
                    raise HTTPException(413, 'Preview body too large', headers=SAFE)
                raw.extend(chunk)
            try:
                data = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique, parse_constant=_invalid, parse_float=_finite_float)
                await run_in_threadpool(self.preview, data, fields)
            except ValidationError as exc:
                return JSONResponse({'message': str(exc), 'errors': exc.errors}, status_code=422, headers=SAFE)
            except (ValueError, UnicodeError, RecursionError):
                raise HTTPException(400, 'Invalid preview request', headers=SAFE) from None
            return Response(status_code=204, headers={**SAFE, 'Precognition-Success': 'true'})

        return router
