from starlette.responses import PlainTextResponse
class RequireHTTPS:
    def __init__(self,app,*,exempt_paths=()):
        self.app=app
        self.exempt=frozenset(exempt_paths)
        if any(not isinstance(p,str) or not p.startswith("/") for p in self.exempt):raise ValueError("Invalid exempt path")
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http" and scope.get("scheme")!="https" and scope.get("path") not in self.exempt:
            return await PlainTextResponse("HTTPS required",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def validate_exemptions(paths):
    if not isinstance(paths,(list,tuple)) or len(paths)>2 or len(set(paths))!=len(paths) or any(p not in ("/health/live","/health/ready") for p in paths):raise ValueError("Only explicit health endpoints may be exempt")
    return frozenset(paths)

def secure_scheme(scope):
    return scope.get("scheme")=={"http":"https","websocket":"wss"}.get(scope.get("type")) and scope.get("type") in ("http","websocket")

def health_exempt(scope,paths):
    return scope.get("type")=="http" and scope.get("method") in ("GET","HEAD") and scope.get("path") in paths and not scope.get("query_string",b"")

def scheme_decision(scope,paths):
    if scope.get("type") not in ("http","websocket"):return "passthrough"
    if secure_scheme(scope):return "secure"
    if health_exempt(scope,paths):return "health_exempt"
    return "denied"

def https_required_response():
    return PlainTextResponse("HTTPS required",status_code=400,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

class StrictHTTPS:
    def __init__(self,app,*,exempt_paths=()):
        self.app=app;self.exempt=validate_exemptions(exempt_paths)
    async def __call__(self,scope,receive,send):
        if scheme_decision(scope,self.exempt)!="denied":return await self.app(scope,receive,send)
        if scope["type"]=="websocket":
            await send({"type":"websocket.close","code":1008});return
        await https_required_response()(scope,receive,send)

def install_strict_https(app,*,exempt_paths=()):
    validate_exemptions(exempt_paths);app.add_middleware(StrictHTTPS,exempt_paths=tuple(exempt_paths))
    return app

def scope_report(scopes,*,exempt_paths=()):
    from collections import Counter
    paths=validate_exemptions(exempt_paths)
    if not isinstance(scopes,(list,tuple)) or len(scopes)>100:raise ValueError("Invalid scope sample")
    return dict(Counter(scheme_decision(s,paths) for s in scopes))

def require_secure_scopes(scopes,*,exempt_paths=()):
    report=scope_report(scopes,exempt_paths=exempt_paths)
    if report.get("denied",0):raise RuntimeError("Insecure transport detected")
    return report

def exemption_changes(previous,current):
    a,b=map(validate_exemptions,(previous,current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}
