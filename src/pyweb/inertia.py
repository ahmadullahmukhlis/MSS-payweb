"""Inertia v2 response adapter with request-scoped, selectively resolved props."""
from dataclasses import dataclass
import inspect
import json
import re
import logging
import time
from markupsafe import Markup
from urllib.parse import quote, unquote, urlsplit
from fastapi.encoders import jsonable_encoder
from starlette.responses import JSONResponse, HTMLResponse, Response, RedirectResponse
from jinja2 import Environment, select_autoescape

SAFE={'Vary':'X-Inertia','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
KEY=re.compile(r'[A-Za-z_][A-Za-z0-9_-]{0,79}\Z')
RESERVED={'__proto__','constructor','prototype'}
CONTROL_HEADERS=('x-inertia','x-inertia-version','x-inertia-error-bag','x-inertia-partial-component',
                 'x-inertia-partial-data','x-inertia-partial-except','x-inertia-reset',
                 'x-inertia-except-once-props','x-inertia-infinite-scroll-merge-intent')


def key(value):
    return isinstance(value,str) and KEY.fullmatch(value) and value not in RESERVED


def local_url(value):
    if not isinstance(value,str) or len(value)>8192 or not value.startswith('/') or value.startswith('//') or '\\' in value or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError('Expected a local absolute path')
    parts=urlsplit(value)
    decoded=unquote(parts.path)
    if parts.netloc or parts.scheme or decoded.startswith('//') or '\\' in decoded or any(ord(c)<32 or ord(c)==127 for c in decoded):
        raise ValueError('Expected a local absolute path')
    return quote(value,safe="/%?&=:+;,@!$'()*[]~-._#")


def _resolve(value):
    value=value() if callable(value) else value
    if inspect.isawaitable(value):
        if inspect.iscoroutine(value):value.close()
        raise TypeError('Inertia prop loaders must be synchronous')
    return jsonable_encoder(value)


@dataclass(frozen=True)
class Prop:
    value: object
    mode: str='normal'
    group: str='default'
    merge: str|None=None
    match: str|None=None

    def __post_init__(self):
        if self.mode not in ('normal','optional','always','deferred') or not key(self.group) or self.merge not in (None,'append','prepend','deep') or (self.match is not None and (not key(self.match) or self.merge not in ('append','prepend'))):
            raise ValueError('Invalid prop options')


def lazy(loader):return Prop(loader)
def optional(loader):return Prop(loader,'optional')
def always(value):return Prop(value,'always')
def deferred(loader,group='default'):return Prop(loader,'deferred',group)
def merge(value,*,prepend=False,match=None):return Prop(value,merge='prepend' if prepend else 'append',match=match)
def deep_merge(value):return Prop(value,merge='deep')


def _keys(request,header):
    raw=request.headers.get(header,'')
    if len(raw)>8192:raise ValueError('Partial header too large')
    return {k for k in (part.strip() for part in raw.split(',')) if key(k)}


class Inertia:
    def __init__(self,asset_url='/assets/app.js',version='1',*,shared=None,encrypt_history=False,ssr=None,root_template=None):
        if shared is not None and not callable(shared):raise TypeError('Shared props must be request-scoped callback')
        if type(encrypt_history) is not bool:raise ValueError('Invalid history setting')
        if ssr is not None and not callable(ssr):raise TypeError('SSR must be a trusted callable')
        if root_template is not None and (not isinstance(root_template,str) or not root_template.strip()):raise ValueError('Expected a nonempty trusted root template')
        self.root_template=root_template
        self.ssr=ssr
        self.asset_url=local_url(asset_url);self.version=str(version);self.shared=shared;self.encrypt_history=encrypt_history
        self.env=Environment(autoescape=select_autoescape(default=True))
        self.template=self.env.from_string(root_template if root_template is not None else '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><script type="module" src="{{ asset }}"></script></head><body><div id="app" data-page="{{ page }}">{{ ssr }}</div></body></html>')

    def redirect(self,request,target):
        return RedirectResponse(local_url(target),status_code=303 if request.method not in ('GET','HEAD') else 302,headers=SAFE)

    def location(self,request,target):
        target=local_url(target)
        if self.is_inertia_request(request):return Response(status_code=409,headers={**SAFE,'X-Inertia-Location':target})
        return self.redirect(request,target)

    def render(self,request,component,props=None,*,errors=None,clear_history=False,encrypt_history=None,status_code=200):
        if not isinstance(component,str) or not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*',component) or len(component)>200:raise ValueError('Invalid page component')
        if type(clear_history) is not bool or (encrypt_history is not None and type(encrypt_history) is not bool):raise ValueError('Invalid history setting')
        try:url=local_url(request.url.path+('?' + request.url.query if request.url.query else ''))
        except ValueError:return Response(status_code=400,headers=SAFE)
        # Reject ambiguous protocol metadata before evaluating any prop loaders.
        for header in CONTROL_HEADERS:
            values=request.headers.getlist(header)
            if len(values)>1 or any(len(value)>8192 or any(ord(c)<32 or ord(c)==127 for c in value) for value in values):
                return Response(status_code=400,headers=SAFE)
        inertia=request.headers.get('X-Inertia')=='true'
        if inertia and request.headers.get('X-Inertia-Infinite-Scroll-Merge-Intent') not in (None,'append','prepend'):
            return Response(status_code=400,headers=SAFE)
        if inertia and request.method=='GET' and request.headers.get('X-Inertia-Version') not in (None,self.version):return self.location(request,url)
        partial=inertia and request.headers.get('X-Inertia-Partial-Component')==component
        try:
            only=_keys(request,'X-Inertia-Partial-Data') if partial else set()
            except_keys=_keys(request,'X-Inertia-Partial-Except') if partial else set()
            reset=_keys(request,'X-Inertia-Reset') if partial else set()
            cached=_keys(request,'X-Inertia-Except-Once-Props') if inertia else set()
        except ValueError:return Response(status_code=400,headers=SAFE)
        shared=self.shared(request) if self.shared is not None else {}
        if not isinstance(shared,dict) or (props is not None and not isinstance(props,dict)):raise TypeError('Props must be dictionaries')
        combined={**shared,**(props or {})}
        if errors is not None:
            if not isinstance(errors,dict):raise TypeError('Errors must be a dictionary')
            combined['errors']=always(errors)
        if any(not key(k) for k in combined):raise ValueError('Invalid prop key')
        page={'component':component,'props':{},'url':url,'version':self.version,'clearHistory':clear_history,'encryptHistory':self.encrypt_history if encrypt_history is None else encrypt_history}
        from .inertia_extras import Once, Scroll
        groups={}
        once_keys=set()
        for name,value in combined.items():
            if isinstance(value,Once):
                cache_key=value.cache_key or name
                if cache_key in once_keys:raise ValueError('Duplicate once key')
                once_keys.add(cache_key)
                page.setdefault('onceProps',{})[cache_key]={'prop':name,'expiresAt':value.expires_at}
                selected=not partial or (not only or name in only) and name not in except_keys
                if selected and (cache_key not in cached or value.fresh or name in only or name in reset or clear_history or (value.expires_at is not None and value.expires_at<=int(time.time()*1000))):
                    page['props'][name]=_resolve(value.value)
                continue
            if isinstance(value,Scroll):
                if partial and ((only and name not in only) or name in except_keys):continue
                resolved=_resolve(value.value)
                if not isinstance(resolved,dict) or not isinstance(resolved.get('data'),list):raise ValueError('Scroll data must contain an array')
                page['props'][name]=resolved
                page.setdefault('scrollProps',{})[name]={'pageName':value.page_name,'previousPage':value.previous,'nextPage':value.next,'currentPage':value.current}
                if name not in reset:
                    direction=request.headers.get('X-Inertia-Infinite-Scroll-Merge-Intent') if partial else None
                    page.setdefault('prependProps' if direction=='prepend' else 'mergeProps',[]).append(name+'.data')
                    if value.match:page.setdefault('matchPropsOn',[]).append(name+'.data.'+value.match)
                continue
            prop=value if isinstance(value,Prop) else Prop(value)
            if not partial and prop.mode=='deferred':groups.setdefault(prop.group,[]).append(name);continue
            if prop.mode!='always':
                if prop.mode in ('optional','deferred') and not (partial and (name in only or (not only and bool(except_keys)))):continue
                if partial and ((only and name not in only) or name in except_keys):continue
            resolved=_resolve(prop.value)
            page['props'][name]=resolved
            if partial and prop.merge and name not in reset:
                if prop.merge in ('append','prepend') and not isinstance(resolved,list):raise ValueError('Array merge requires list')
                if prop.merge=='deep' and not isinstance(resolved,(dict,list)):raise ValueError('Deep merge requires object or list')
                page.setdefault({'append':'mergeProps','prepend':'prependProps','deep':'deepMergeProps'}[prop.merge],[]).append(name)
                if prop.match:page.setdefault('matchPropsOn',[]).append(name+'.'+prop.match)
        if groups:page['deferredProps']=groups
        # Validate JSON for both representations before encoding it into the HTML attribute.
        encoded=json.dumps(page,allow_nan=False,ensure_ascii=True,separators=(',',':'))
        if inertia:return JSONResponse(page,status_code=status_code,headers={**SAFE,'X-Inertia':'true'})
        markup=''
        if self.ssr is not None and request.method=='GET':
            try:
                rendered=self.ssr(json.loads(encoded))
                if inspect.iscoroutine(rendered):rendered.close();raise TypeError('SSR renderer must be synchronous')
                if not isinstance(rendered,Markup) or len(rendered.encode())>1048576:raise ValueError('Expected bounded trusted SSR markup')
                markup=rendered
            except Exception:logging.getLogger(__name__).warning('Inertia SSR failed; using client rendering')
        return HTMLResponse(self.template.render(asset=self.asset_url,page=encoded,ssr=markup),status_code=status_code,headers=SAFE)

    def with_version(self,version):
        return Inertia(self.asset_url,version,shared=self.shared,encrypt_history=self.encrypt_history,ssr=self.ssr,root_template=self.root_template)

    def with_asset(self,asset_url):
        return Inertia(asset_url,self.version,shared=self.shared,encrypt_history=self.encrypt_history,ssr=self.ssr,root_template=self.root_template)

    def with_history_encryption(self,enabled=True):
        return Inertia(self.asset_url,self.version,shared=self.shared,encrypt_history=enabled,ssr=self.ssr,root_template=self.root_template)

    def with_renderer(self,renderer):
        return Inertia(self.asset_url,self.version,shared=self.shared,encrypt_history=self.encrypt_history,ssr=renderer,root_template=self.root_template)

    def with_shared(self,callback):
        if not callable(callback):raise TypeError('Shared callback required')
        previous=self.shared
        def combined(request):
            old=previous(request) if previous else {}
            new=callback(request)
            if not isinstance(old,dict) or not isinstance(new,dict):raise TypeError('Shared props must be dictionaries')
            return {**old,**new}
        return Inertia(self.asset_url,self.version,shared=combined,encrypt_history=self.encrypt_history,ssr=self.ssr,root_template=self.root_template)

    def is_inertia_request(self,request):
        return request.headers.getlist('x-inertia')==['true']

    def version_matches(self,request):
        values=request.headers.getlist('x-inertia-version')
        return not values or values==[self.version]

    def partial_selection(self,request,component):
        if not isinstance(component,str) or not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*',component) or len(component)>200:raise ValueError('Invalid page component')
        if not self.is_inertia_request(request) or request.headers.getlist('x-inertia-partial-component')!=[component]:return None
        headers=('x-inertia-partial-data','x-inertia-partial-except','x-inertia-reset')
        if any(len(request.headers.getlist(h))>1 or any(len(v)>8192 or any(ord(c)<32 or ord(c)==127 for c in v) for v in request.headers.getlist(h)) for h in headers):raise ValueError('Ambiguous or invalid selection')
        return {h:tuple(sorted(_keys(request,h))) for h in headers}

    def render_validation(self,request,component,errors,props=None):
        if not isinstance(errors,dict):raise TypeError('Errors must be a dictionary')
        return self.render(request,component,props,errors=errors,status_code=422)

    def render_logout(self,request,component,props=None):
        return self.render(request,component,props,clear_history=True,encrypt_history=True)

    def with_root_template(self,template):
        """Use trusted application-owned Jinja markup with asset, page and ssr context."""
        return Inertia(self.asset_url,self.version,shared=self.shared,encrypt_history=self.encrypt_history,ssr=self.ssr,root_template=template)
