class InertiaVary:
    headers=(b"x-inertia",b"x-inertia-version",b"x-inertia-partial-component",b"x-inertia-partial-data",b"x-inertia-partial-except",b"x-inertia-reset",b"x-inertia-except-once-props",b"x-inertia-infinite-scroll-merge-intent")
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                names={x.strip().lower() for k,v in headers if k.lower()==b"vary" for x in v.split(b",")}
                if b"x-inertia" in names and b"*" not in names:
                    names.update(self.headers)
                    headers=[(k,v) for k,v in headers if k.lower()!=b"vary"]
                    message={**message,"headers":headers+[(b"vary",b", ".join(sorted(names)))]}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)

def vary_tokens(headers):
    import re
    tokens=set()
    for name,value in headers:
        if name.lower()==b"vary":
            for token in value.split(b","):
                token=token.strip().lower()
                if not token or not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9a-z-]+",token):
                    raise ValueError("Invalid Vary token")
                tokens.add(token)
    return frozenset(tokens)

def required_vary():
    return frozenset(InertiaVary.headers)

def missing_vary(headers):
    names=vary_tokens(headers)
    return () if b"*" in names else tuple(sorted(required_vary()-names))

def has_complete_vary(headers):
    return not missing_vary(headers)

def merge_vary(headers):
    headers=list(headers)
    names=vary_tokens(headers)
    if b"*" in names:
        names={b"*"}
    else:
        names=names|required_vary()
    return [(k,v) for k,v in headers if k.lower()!=b"vary"]+[(b"vary",b", ".join(sorted(names)))]

def normalize_inertia_vary(headers):
    headers=list(headers)
    names=vary_tokens(headers)
    return merge_vary(headers) if b"x-inertia" in names else headers

def vary_report(headers):
    headers=list(headers)
    names=vary_tokens(headers)
    return {"wildcard":b"*" in names,"tokens":tuple(sorted(names)),"missing":missing_vary(headers)}

def require_complete_vary(headers):
    headers=list(headers)
    if not has_complete_vary(headers):
        raise AssertionError("Missing Inertia Vary dimensions")
    return headers

def rewrite_response_start(message):
    if message.get("type")!="http.response.start":
        return message
    return {**message,"headers":normalize_inertia_vary(message.get("headers",[]))}

class StrictInertiaVary:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http":
            return await self.app(scope,receive,send)
        async def wrapped(message):
            await send(rewrite_response_start(message))
        return await self.app(scope,receive,wrapped)
