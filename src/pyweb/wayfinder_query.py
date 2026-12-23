"""Extend generated TypeScript routes with typed query serialization and form descriptors."""
from .wayfinder import generate_typescript

HELPERS = """
export type QueryValue = string | number | boolean | null | undefined;
export type Query = Readonly<Record<string, QueryValue | readonly QueryValue[]>>;
export function withQuery(route: Route, query: Query = {}): Route {
  const params = new URLSearchParams();
  const entries = Object.entries(query);
  if (entries.length > 100) throw new Error('Too many query keys');
  for (const [key, value] of entries) {
    if (!/^[A-Za-z_][A-Za-z0-9_.-]{0,79}$/.test(key) ||
        ['constructor','prototype','__proto__'].includes(key)) throw new Error('Invalid query key');
    const values = Array.isArray(value) ? value : [value];
    if (values.length > 100) throw new Error('Too many query values');
    for (const item of values) {
      if (item === null || item === undefined) continue;
      if (!['string','number','boolean'].includes(typeof item) ||
          (typeof item === 'number' && !Number.isFinite(item))) throw new Error('Invalid query value');
      params.append(key, String(item));
    }
  }
  const encoded = params.toString();
  if (encoded.length > 8192) throw new Error('Query too large');
  if (!route.url.startsWith('/') || route.url.startsWith('//') ||
      /[?#\\\\\\x00-\\x20]/.test(route.url)) throw new Error('Invalid route URL');
  return { ...route, url: route.url + (encoded ? '?' + encoded : '') };
}
export type FormRoute = { action: string; method: 'get' | 'post' };
export function form(route: Route): FormRoute {
  if (!route.url.startsWith("/") || route.url.startsWith("//") || route.url.includes(String.fromCharCode(92)) || /[\\x00-\\x20]/.test(route.url)) throw new Error("Invalid form action");
  if (route.method === 'GET') return {action: route.url, method: 'get'};
  if (route.method === 'POST') return {action: route.url, method: 'post'};
  throw new Error('Native forms support GET and POST only; use a fetch adapter for other methods');
}
"""

def generate(app,*,names):
    return generate_typescript(app,names=names)+HELPERS

def query_key(name):
    import re
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,79}',name) or name in ('constructor','prototype','__proto__'):raise ValueError('Invalid query key')
    return name

def query_scalar(value):
    import math
    if value is None:return None
    if type(value) is bool:return 'true' if value else 'false'
    if type(value) is str:return value
    if type(value) in (int,float) and math.isfinite(value) and abs(value)<=2**53-1:return str(value)
    raise ValueError('Invalid query value')

def query_pairs(query):
    from collections.abc import Mapping
    if not isinstance(query,Mapping) or len(query)>100:raise ValueError('Invalid query')
    result=[]
    for key,value in query.items():
        query_key(key);values=value if isinstance(value,(tuple,list)) else (value,)
        if len(values)>100:raise ValueError('Too many query values')
        result.extend((key,s) for item in values if (s:=query_scalar(item)) is not None)
    return tuple(result)

def encode_query(query):
    from urllib.parse import urlencode
    encoded=urlencode(query_pairs(query))
    if len(encoded)>8192:raise ValueError('Query too large')
    return encoded

def validate_route_url(url,*,allow_query=False):
    from urllib.parse import urlsplit
    if not isinstance(url,str) or not url.startswith('/') or url.startswith('//') or '\\' in url or '#' in url or any(ord(c)<=32 or ord(c)==127 for c in url) or not allow_query and '?' in url:raise ValueError('Invalid route URL')
    parts=urlsplit(url)
    if parts.scheme or parts.netloc:raise ValueError('Invalid route origin')
    return url

def route_descriptor(method,url):
    if method not in ('GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'):raise ValueError('Invalid HTTP method')
    return {'method':method,'url':validate_route_url(url,allow_query=True)}

def route_with_query(route,query):
    url=validate_route_url(route['url']);encoded=encode_query(query)
    return route_descriptor(route['method'],url+('?' +encoded if encoded else ''))

def route_form(route):
    r=route_descriptor(route['method'],route['url'])
    if r['method'] not in ('GET','POST'):raise ValueError('Native form method unsupported')
    return {'action':r['url'],'method':r['method'].lower()}

def route_method_override(route):
    r=route_descriptor(route['method'],route['url'])
    if r['method'] in ('GET','POST'):return {**route_form(r),'fields':{}}
    if r['method'] not in ('PUT','PATCH','DELETE'):raise ValueError('Unsupported override')
    return {'action':r['url'],'method':'post','fields':{'_method':r['method']}}

def route_replace_query(route,query):
    from urllib.parse import urlsplit,parse_qsl,urlunsplit,urlencode
    r=route_descriptor(route['method'],route['url']);parts=urlsplit(r['url']);replacement=query_pairs(query);keys=set(query)
    old=parse_qsl(parts.query,keep_blank_values=True,max_num_fields=1000)
    for k,_ in old:query_key(k)
    encoded=urlencode([(k,v) for k,v in old if k not in keys]+list(replacement))
    if len(encoded)>8192:raise ValueError('Query too large')
    return route_descriptor(r['method'],urlunsplit(('', '',parts.path,encoded,'')))
