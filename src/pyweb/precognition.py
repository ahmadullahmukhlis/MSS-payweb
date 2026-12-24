"""Side-effect-free validation previews using the same rules as final submissions."""
import inspect
import asyncio
import math
import re
from collections.abc import Mapping
from itertools import islice
from fastapi import APIRouter, Depends, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .validation import Validator, ValidationError
from .http_json_body_strict import decode_strict_json, json_content_type
from .http_request_size_limit import read_checked_body

NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,79}\Z')
SAFE = {'Cache-Control': 'no-store', 'Vary': 'Precognition, Precognition-Validate-Only', 'Precognition': 'true'}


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

    def router(self, current_user, authorize, *, path='/validate', max_bytes=32768, max_messages=1024, intake_timeout=10):
        if not callable(current_user) or not callable(authorize):
            raise TypeError('Authentication and authorization callbacks required')
        if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
            raise ValueError('Invalid body limit')
        if (type(max_messages) is not int or not 1 <= max_messages <= 100000
                or type(intake_timeout) not in (int,float) or not math.isfinite(intake_timeout)
                or not 0 < intake_timeout <= 120):
            raise ValueError('Invalid preview intake policy')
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
            try:
                json_content_type(request)
            except HTTPException as exc:
                raise HTTPException(exc.status_code,exc.detail,headers=SAFE) from None
            encodings = headers.getlist('content-encoding')
            if encodings and [value.strip().lower() for value in encodings] != ['identity']:
                raise HTTPException(415, 'Unsupported content encoding', headers=SAFE)
            try:
                async with asyncio.timeout(intake_timeout):
                    cached=getattr(request,"_body",None)
                    if cached is not None:
                        async def receive_cached():
                            return {"type":"http.request","body":cached,"more_body":False}
                        receive=receive_cached
                    elif getattr(request,"_stream_consumed",False):
                        raise ValueError("Request stream already consumed")
                    else:
                        receive=request.receive
                    raw = await read_checked_body(request.scope,receive,
                            max_bytes=max_bytes,max_messages=max_messages)
                if raw is None:
                    raise ValueError('Disconnected')
                data = decode_strict_json(raw,max_bytes=max_bytes)
                await run_in_threadpool(self.preview, data, fields)
            except TimeoutError:
                raise HTTPException(408,'Preview intake timed out',headers=SAFE) from None
            except OverflowError:
                raise HTTPException(413,'Preview body too large',headers=SAFE) from None
            except ValidationError as exc:
                return JSONResponse({'message': str(exc), 'errors': exc.errors}, status_code=422, headers=SAFE)
            except (ValueError, UnicodeError, RecursionError):
                raise HTTPException(400, 'Invalid preview request', headers=SAFE) from None
            return Response(status_code=204, headers={**SAFE, 'Precognition-Success': 'true'})

        return router
