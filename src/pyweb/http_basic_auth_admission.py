"""Opt-in Basic authentication for HTTPS application routes."""
from inspect import isawaitable, iscoroutinefunction
from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .http_basic_challenge import basic_challenge_headers, basic_require_single_header
from .distributed_rate_limit_route_contract import scoped_key, validate_namespace

PRIVATE = {"Cache-Control": "no-store", "Vary": "Authorization"}


async def invoke(callback, *args):
    if iscoroutinefunction(callback):
        return await callback(*args)
    value = await run_in_threadpool(callback, *args)
    return await value if isawaitable(value) else value


class BasicAdmission:
    def __init__(self, verify, *, realm, limiter, identity, authorize=None,
                 namespace="basic-auth", retry_after=60):
        if not callable(verify) or not callable(identity) or not callable(getattr(limiter, "allow", None)):
            raise TypeError("Verifier, limiter and request identity are required")
        if authorize is not None and not callable(authorize):
            raise TypeError("Invalid authorization policy")
        if type(retry_after) is not int or not 1 <= retry_after <= 86400:
            raise ValueError("Invalid retry interval")
        self.verify = verify
        self.identity = identity
        self.limiter = limiter
        self.authorize = authorize
        self.namespace = validate_namespace(namespace)
        self.retry_after = retry_after
        self.realm = realm
        self.challenge = {**basic_challenge_headers(realm), **PRIVATE}

    async def throttle(self, request):
        try:
            identity = await invoke(self.identity, request)
            key = scoped_key(self.namespace, identity)
        except (ValueError, UnicodeError):
            raise HTTPException(400, "Invalid authentication request", headers=PRIVATE) from None
        except Exception:
            raise HTTPException(503, "Authentication unavailable", headers=PRIVATE) from None
        try:
            decision = await invoke(self.limiter.allow, key)
        except Exception:
            raise HTTPException(503, "Authentication unavailable", headers=PRIVATE) from None
        if type(decision) is not bool:
            raise HTTPException(503, "Authentication unavailable", headers=PRIVATE)
        if not decision:
            raise HTTPException(429, "Too many authentication attempts",
                                headers={**PRIVATE, "Retry-After": str(self.retry_after)})

    async def authenticate(self, request):
        if request.scope.get("scheme") != "https":
            raise HTTPException(400, "HTTPS required", headers=PRIVATE)
        await self.throttle(request)
        try:
            username, password = basic_require_single_header(
                request.headers.getlist("authorization"), realm=self.realm)
        except HTTPException:
            raise HTTPException(401, "Authentication required", headers=self.challenge) from None
        try:
            verified = await invoke(self.verify, username, password)
        except Exception:
            raise HTTPException(503, "Authentication unavailable", headers=PRIVATE) from None
        if type(verified) is not bool:
            raise HTTPException(503, "Authentication unavailable", headers=PRIVATE)
        if not verified:
            raise HTTPException(401, "Authentication required", headers=self.challenge)
        if self.authorize is not None:
            try:
                granted = await invoke(self.authorize, username)
            except Exception:
                raise HTTPException(503, "Authorization unavailable", headers=PRIVATE) from None
            if granted is not True:
                raise HTTPException(403, "Access denied", headers=PRIVATE)
        return username

    def dependency(self):
        async def check(request: Request):
            return await self.authenticate(request)
        return check
