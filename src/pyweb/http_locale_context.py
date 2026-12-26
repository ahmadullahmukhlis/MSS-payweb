"""Explicit request-local locale selection. Never mutate global process locale."""
from contextvars import ContextVar
from contextlib import contextmanager
from .http_accept_language_parser import supported_languages,language_from_headers,select_language
from starlette.responses import JSONResponse

_locale=ContextVar("pyweb_http_locale",default=None)

def locale_policy(languages,*,default):
    rows=supported_languages(languages)
    if default not in rows:raise ValueError("Unsupported default")
    return rows,default

def current_locale(default=None):
    value=_locale.get()
    return default if value is None else value

def require_locale():
    value=_locale.get()
    if value is None:raise RuntimeError("No active locale")
    return value

@contextmanager
def bind_locale(language):
    supported_languages([language])
    token=_locale.set(language)
    try:yield language
    finally:_locale.reset(token)

def locale_header(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000:raise ValueError("Too many request headers")
    return language_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"accept-language")

def locale_select(scope,languages,*,default,strict=False):
    rows,default=locale_policy(languages,default=default)
    if type(strict) is not bool:raise ValueError("Invalid strict policy")
    value=select_language(locale_header(scope),rows,default=default)
    if value is None and not strict:return default
    return value

def locale_response_headers(headers,language):
    supported_languages([language])
    rows=list(headers)
    existing=[v for k,v in rows if k.lower()==b"content-language"]
    # Preserve an explicit application-selected representation language.
    if not existing:rows.append((b"content-language",language.encode("ascii")))
    vary=[v.decode("ascii") for k,v in rows if k.lower()==b"vary"]
    fields=[]
    seen=set()
    for v in vary:
        for part in v.split(","):
            field=part.strip()
            if field and field.lower() not in seen:
                fields.append(field)
                seen.add(field.lower())
    if "*" in fields:value="*"
    else:
        if not any(f.lower()=="accept-language" for f in fields):fields.append("Accept-Language")
        value=", ".join(fields)
    rows=[(k,v) for k,v in rows if k.lower()!=b"vary"]
    rows.append((b"vary",value.encode("ascii")))
    return rows

def locale_rejection(status):
    if status not in (400,406):raise ValueError("Invalid locale rejection")
    return JSONResponse({"detail":"Invalid language header" if status==400 else "No acceptable language"},status_code=status,headers={"Vary":"Accept-Language","Cache-Control":"no-store"})

class LocaleMiddleware:
    def __init__(self,app,*,languages,default,strict=False):
        if not callable(app) or type(strict) is not bool:raise ValueError("Invalid locale middleware")
        self.app=app;self.languages,self.default=locale_policy(languages,default=default);self.strict=strict
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            await self.app(scope,receive,send);return
        try:language=locale_select(scope,self.languages,default=self.default,strict=self.strict)
        except (UnicodeError,ValueError):
            await locale_rejection(400)(scope,receive,send);return
        if language is None:
            await locale_rejection(406)(scope,receive,send);return
        async def localized(message):
            if message["type"]=="http.response.start":
                message={**message,"headers":locale_response_headers(message.get("headers",()),language)}
            await send(message)
        with bind_locale(language):await self.app(scope,receive,localized)

def install_locale_middleware(app,*,languages,default,strict=False):
    locale_policy(languages,default=default)
    if type(strict) is not bool:raise ValueError("Invalid locale policy")
    app.add_middleware(LocaleMiddleware,languages=languages,default=default,strict=strict)
    return app
