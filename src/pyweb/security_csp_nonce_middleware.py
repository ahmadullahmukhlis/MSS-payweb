from contextvars import ContextVar
from .security_content_security_policy_builder import csp_nonce,csp_with_nonce,csp_serialize,csp_require_restrictive
_nonce=ContextVar("pyweb_csp_nonce",default=None)

def nonce_policy(directives,*,styles=False):
    if type(styles) is not bool:raise ValueError('Invalid style policy')
    rows=csp_require_restrictive(directives)
    for sources in rows.values():
        if any(v.startswith("'nonce-") or v in ("'unsafe-inline'","'unsafe-eval'","*","data:") for v in sources):raise ValueError('Unsafe static CSP source')
    if 'script-src' not in rows:raise ValueError('Explicit script-src required')
    if styles and 'style-src' not in rows:raise ValueError('Explicit style-src required')
    return rows

def current_nonce():
    value=_nonce.get()
    if value is None:raise RuntimeError('No active CSP nonce')
    return value

def nonce_scope():
    from contextlib import contextmanager
    @contextmanager
    def scope():
        value=csp_nonce();token=_nonce.set(value)
        try:yield value
        finally:_nonce.reset(token)
    return scope()

def nonce_header(directives,nonce,*,styles=False):
    rows=nonce_policy(directives,styles=styles);rows=csp_with_nonce(rows,nonce)
    if styles:rows=csp_with_nonce(rows,nonce,name='style-src')
    return csp_serialize(rows)

def nonce_template_context(context=None):
    if context is not None and not isinstance(context,dict):raise TypeError('Expected template context')
    result=dict(context or {})
    if 'csp_nonce' in result:raise ValueError('Reserved template field')
    result['csp_nonce']=current_nonce()
    return result

def nonce_dependency():
    return current_nonce()

def html_response_headers(headers,policy):
    result=[];is_html=False
    for key,value in headers:
        if key.lower()==b'content-type' and value.split(b';',1)[0].strip().lower() in (b'text/html',b'application/xhtml+xml'):is_html=True
        if key.lower()!=b'content-security-policy':result.append((key,value))
    result.append((b'content-security-policy',policy.encode('ascii')))
    if is_html:
        result=[(k,v) for k,v in result if k.lower() not in (b'cache-control',b'etag',b'last-modified',b'expires')]
        result.append((b'cache-control',b'no-store'))
    return result

def nonce_middleware(app,*,directives,styles=False):
    if not callable(app):raise TypeError('ASGI app required')
    rows=nonce_policy(directives,styles=styles)
    async def middleware(scope,receive,send):
        if scope['type']!='http':return await app(scope,receive,send)
        with nonce_scope() as nonce:
            policy=nonce_header(rows,nonce,styles=styles)
            async def wrapped(message):
                if message['type']=='http.response.start':message={**message,'headers':html_response_headers(message.get('headers',[]),policy)}
                await send(message)
            await app(scope,receive,wrapped)
    return middleware

def install_nonce_middleware(app,*,directives,styles=False):
    from fastapi import FastAPI
    if not isinstance(app,FastAPI):raise TypeError('FastAPI application required')
    rows=nonce_policy(directives,styles=styles)
    app.add_middleware(nonce_middleware,directives=rows,styles=styles)
    return app

def render_nonce_template(renderer,template,context=None):
    from .orm_tools import sync_call
    if not callable(renderer):raise TypeError('Renderer required')
    return sync_call(renderer,template,nonce_template_context(context))
