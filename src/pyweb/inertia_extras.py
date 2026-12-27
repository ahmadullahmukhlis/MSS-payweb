"""Explicit once/scroll metadata and session-backed Inertia validation."""
from dataclasses import dataclass
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from .inertia import Inertia, key, local_url, CONTROL_HEADERS


@dataclass(frozen=True)
class Once:
    value: object
    cache_key: str | None = None
    expires_at: int | None = None
    fresh: bool = False

    def __post_init__(self):
        if self.cache_key is not None and not key(self.cache_key): raise ValueError('Invalid once key')
        if self.expires_at is not None and (type(self.expires_at) is not int or not 0 < self.expires_at < 2**53): raise ValueError('Invalid expiry')
        if type(self.fresh) is not bool: raise ValueError('Invalid fresh flag')


@dataclass(frozen=True)
class Scroll:
    value: object
    current: int
    previous: int | None = None
    next: int | None = None
    page_name: str = 'page'
    match: str | None = None

    def __post_init__(self):
        if type(self.current) is not int or not 1 <= self.current < 2**53: raise ValueError('Invalid current page')
        if self.previous is not None and (type(self.previous) is not int or not 1 <= self.previous < self.current): raise ValueError('Invalid previous page')
        if self.next is not None and (type(self.next) is not int or not self.current < self.next < 2**53): raise ValueError('Invalid next page')
        if not key(self.page_name) or self.match is not None and not key(self.match): raise ValueError('Invalid scroll options')


def once(loader, *, cache_key=None, expires_at=None, fresh=False):
    return Once(loader, cache_key, expires_at, fresh)


def scroll(loader, *, current, previous=None, next=None, page_name='page', match=None):
    return Scroll(loader, current, previous, next, page_name, match)


def safe_errors(errors):
    if not isinstance(errors,dict) or len(errors)>32 or any(not key(k) or not isinstance(v,str) or not 1<=len(v)<=160 for k,v in errors.items()):
        raise ValueError('Invalid validation errors')
    return errors


class SessionInertia(Inertia):
    """Authenticated session validation only; application chooses trusted targets."""
    def __init__(self, flash, *args, bags=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.flash=flash;self.bags=frozenset(bags)
        if any(not key(b) for b in self.bags):raise ValueError('Invalid error bag')

    def _configured(self, **changes):
        """Clone configuration without dropping the session validation adapter."""
        options = dict(asset_url=self.asset_url, version=self.version,
                       shared=self.shared, encrypt_history=self.encrypt_history,
                       ssr=self.ssr)
        if hasattr(self, 'root_template'):
            options['root_template'] = self.root_template
        options.update(changes)
        return SessionInertia(self.flash, bags=self.bags, **options)

    def with_version(self, version):
        return self._configured(version=version)

    def with_asset(self, asset_url):
        return self._configured(asset_url=asset_url)

    def with_history_encryption(self, enabled=True):
        return self._configured(encrypt_history=enabled)

    def with_renderer(self, renderer):
        return self._configured(ssr=renderer)

    def with_shared(self, callback):
        if not callable(callback):
            raise TypeError('Shared callback required')
        previous = self.shared

        def combined(request):
            old = previous(request) if previous else {}
            new = callback(request)
            if not isinstance(old, dict) or not isinstance(new, dict):
                raise TypeError('Shared props must be dictionaries')
            return {**old, **new}

        return self._configured(shared=combined)

    def invalid(self,request,target,errors):
        target=local_url(target)
        if '#' in target:raise ValueError('Validation target cannot contain a fragment')
        errors=safe_errors(errors)
        values=request.headers.getlist('X-Inertia-Error-Bag')
        if len(values)>1:raise HTTPException(400,'Ambiguous error bag')
        bag=values[0] if values else None
        if bag is not None:
            if bag not in self.bags:raise HTTPException(400,'Unknown error bag')
            errors={bag:errors}
        self.flash.put(request,'inertia.errors',{'target':target,'errors':errors})
        return self.redirect(request,target)

    def render(self,request,component,props=None,*,errors=None,**kwargs):
        malformed=any(len(request.headers.getlist(h))>1 or any(len(v)>8192 or any(ord(c)<32 or ord(c)==127 for c in v) for v in request.headers.getlist(h)) for h in CONTROL_HEADERS)
        mismatch=self.is_inertia_request(request) and not self.version_matches(request)
        if errors is None and request.method=='GET' and not malformed and not mismatch and not any('prefetch' in request.headers.get(h,'').lower().split(',') or 'prefetch' in request.headers.get(h,'').lower().split() for h in ('Purpose','Sec-Purpose')) and not request.headers.get('X-Inertia-Partial-Component'):
            try:target=local_url(request.url.path+('?' + request.url.query if request.url.query else ''))
            except ValueError:return super().render(request,component,props,errors=errors,**kwargs)
            if request.cookies.get(self.flash.sessions.cookie):
                value=self.flash.pull_if(request,'inertia.errors',lambda v:isinstance(v,dict) and v.get('target')==target)
                errors=value['errors'] if value is not None else {}
        return super().render(request,component,props,errors=errors,**kwargs)

    def install_validation(self,app,targets):
        """Opt-in exception handler for exact mutation routes, never arbitrary Referer."""
        targets={local_url(path):local_url(target) for path,target in targets.items()}
        async def handler(request,exc):
            target=targets.get(request.url.path)
            if target is None or request.method not in ('POST','PUT','PATCH','DELETE') or not self.is_inertia_request(request):
                return await request_validation_exception_handler(request,exc)
            fields={}
            for error in exc.errors()[:32]:
                loc=error.get('loc',())
                field=loc[1] if len(loc)>1 and loc[0]=='body' and key(loc[1]) else 'form'
                fields[field]='Invalid or missing value.'
            try:return await run_in_threadpool(self.invalid,request,target,fields or {'form':'Invalid input.'})
            except HTTPException as exc:return JSONResponse({'detail':exc.detail},status_code=exc.status_code,headers={'Cache-Control':'no-store'})
        app.add_exception_handler(RequestValidationError,handler)
