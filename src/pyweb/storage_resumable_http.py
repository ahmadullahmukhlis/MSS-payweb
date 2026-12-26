"""Authenticated resumable upload routes backed by private staging storage.

The application supplies its own authorization and destination policy. The
manager is process-local; deployments must use sticky routing or a single
worker for this adapter. Staged content is not published until verified.
"""
import asyncio
import re
from hashlib import sha256
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from .http_json_body_strict import strict_json_fields
from .http_request_size_limit import read_checked_body, validate_intake_timeout
from .storage_quarantine_upload_endpoint import upload_key
from .storage_resumable_upload import ResumableUploads
from .orm_tools import sync_call

_PRIVATE = {"Cache-Control": "private, no-store"}


def _response(data, status=200):
    return JSONResponse(data, status_code=status, headers=_PRIVATE)


def _error(status, message):
    return HTTPException(status, message, headers=_PRIVATE)


def _header(request, name, pattern, *, required=True):
    values = request.headers.getlist(name)
    if not values and not required:
        return None
    if len(values) != 1 or not re.fullmatch(pattern, values[0]):
        raise _error(400, "Invalid upload headers")
    return values[0]


class ResumableUploadAPI:
    def __init__(self, manager, disk, *, owner, authorize, max_size=None,
                 ttl=3600, intake_timeout=30, replay_chunks=False):
        if not isinstance(manager, ResumableUploads) or not callable(getattr(disk, "put_stream", None)):
            raise TypeError("Upload manager and streaming disk required")
        if not callable(owner) or not callable(authorize):
            raise TypeError("Explicit upload policies required")
        if max_size is None:max_size=min(104857600,manager.max_total)
        if type(replay_chunks) is not bool:raise ValueError('Invalid replay policy')
        self.replay_chunks=replay_chunks
        if type(max_size) is not int or not 1 <= max_size <= manager.max_total:
            raise ValueError("Invalid upload limit")
        if type(ttl) is not int or not 1 <= ttl <= 86400:
            raise ValueError("Invalid upload lifetime")
        self.manager, self.disk, self.owner, self.authorize = manager, disk, owner, authorize
        self.max_size, self.ttl = max_size, ttl
        self.timeout = validate_intake_timeout(intake_timeout)

    async def _scopes(self, actor, action, key):
        if actor is None:
            raise _error(401, "Authentication required")
        try:
            key = upload_key(key)
            identity = await run_in_threadpool(sync_call, self.owner, actor)
            if not isinstance(identity, str) or not 1 <= len(identity.encode()) <= 512:
                raise ValueError("Invalid owner")
            if await run_in_threadpool(sync_call, self.authorize, actor, action, key) is not True:
                raise _error(403, "Upload denied")
            # Bind session ownership to the intended destination as well as
            # authenticated principal, with unambiguous length framing.
            raw = identity.encode()
            return (sha256(len(raw).to_bytes(4, "big") + raw + key.encode()).hexdigest(),
                    sha256(b"pyweb-upload-quota-v1:" + raw).hexdigest())
        except (ValueError, UnicodeError):
            raise _error(400, "Invalid upload scope") from None

    async def _scope(self,actor,action,key):
        scope,_=await self._scopes(actor,action,key)
        return scope

    async def _operation(self, fn, *args, **kwargs):
        try:
            return await run_in_threadpool(fn, *args, **kwargs)
        except LookupError:
            raise _error(404, "Upload unavailable") from None
        except FileExistsError:
            raise _error(409, "Destination exists") from None
        except OverflowError:
            raise _error(413, "Upload capacity exceeded") from None
        except ValueError:
            raise _error(409, "Upload state or digest mismatch") from None

    @staticmethod
    def _identity(value):
        if not re.fullmatch(r"[a-f0-9]{32}", value):
            raise _error(404, "Upload unavailable")
        return value

    def router(self, current_user, *, prefix="/uploads"):
        if not callable(current_user) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+", prefix):
            raise ValueError("Invalid upload route configuration")
        router = APIRouter(prefix=prefix)

        @router.post("")
        async def start(request: Request, key: str, user=Depends(current_user)):
            scope,quota = await self._scopes(user, "start", key)
            body = await strict_json_fields(request, required=("size", "sha256"),
                                            allowed=("size", "sha256"), max_bytes=1024,timeout=min(120,self.timeout))
            size, digest = body["size"], body["sha256"]
            if type(size) is not int or not 0 <= size <= self.max_size:
                raise _error(413, "Upload size exceeds limit")
            if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise _error(400, "Invalid digest")
            identity = await self._operation(self.manager.start, scope, size, digest, ttl=self.ttl,quota_owner=quota)
            return _response({"id": identity, "size": size, "offset": 0, "ttl": self.ttl}, 201)

        @router.get("/capacity")
        async def capacity(key: str,user=Depends(current_user)):
            _,quota=await self._scopes(user,"capacity",key)
            return _response(await self._operation(self.manager.quota_usage,quota))

        @router.get("/sessions")
        async def sessions(key: str,user=Depends(current_user)):
            scope=await self._scope(user,"inventory",key)
            return _response({"items":await self._operation(self.manager.scoped_inventory,scope)})

        @router.get("/{identity}/progress")
        async def progress(identity: str,key: str,user=Depends(current_user)):
            scope=await self._scope(user,"status",key)
            row=await self._operation(self.manager.progress,scope,self._identity(identity))
            return _response({k:v for k,v in row.items() if k!="expires"})

        @router.get("/{identity}")
        async def status(identity: str, key: str, user=Depends(current_user)):
            scope = await self._scope(user, "status", key)
            row = await self._operation(self.manager.status, scope, self._identity(identity))
            return _response({"size": row["size"], "offset": row["offset"]})

        @router.patch("/{identity}")
        async def append(identity: str, key: str, request: Request, user=Depends(current_user)):
            scope = await self._scope(user, "append", key)
            identity = self._identity(identity)
            await self._operation(self.manager.status, scope, identity)
            offset = int(_header(request, "upload-offset", r"0|[1-9][0-9]{0,18}"))
            digest = _header(request, "x-content-sha256", r"[a-f0-9]{64}")
            _header(request, "content-type", r"application/octet-stream")
            _header(request, "content-encoding", r"identity", required=False)
            try:
                timer=asyncio.timeout(self.timeout)
                async with timer:
                    raw = await read_checked_body(request.scope, request.receive,
                                                  max_bytes=self.manager.max_chunk)
                if timer.expired():raise TimeoutError('Upload intake timed out')
            except TimeoutError:
                raise _error(408, "Upload intake timed out") from None
            except OverflowError:
                raise _error(413, "Chunk exceeds limit") from None
            except ValueError:
                raise _error(400, "Invalid chunk framing") from None
            if not raw:
                raise _error(400, "Expected chunk bytes")
            if self.replay_chunks:
                return _response(await self._operation(self.manager.append_replay,scope,identity,offset,raw,sha256=digest))
            offset = await self._operation(self.manager.append, scope, identity, offset, raw, sha256=digest)
            return _response({"offset": offset})

        @router.post("/{identity}/complete")
        async def complete(identity: str, key: str, user=Depends(current_user)):
            scope = await self._scope(user, "complete", key)
            row = await self._operation(self.manager.complete, scope, self._identity(identity),
                                        self.disk, key, overwrite=False)
            return _response(row, 201)

        @router.delete("/{identity}")
        async def abort(identity: str, key: str, user=Depends(current_user)):
            scope = await self._scope(user, "abort", key)
            await self._operation(self.manager.abort, scope, self._identity(identity))
            return _response({"aborted": True})

        return router
