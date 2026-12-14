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
