"""Browser account forms using existing Auth and Fortify endpoints."""
from fastapi import APIRouter
from starlette.responses import HTMLResponse,Response
from importlib.resources import files
from jinja2 import Environment,select_autoescape
from .inertia import local_url

FORMS={
"register":("Create account","/auth/register",("email","password","password_confirmation")),
"forgot":("Reset password","/account/password/forgot",("email",)),
"reset":("Choose a new password","/account/password/reset",("token","password","password_confirmation")),
"verify":("Verify email","/account/email/verify",("token",)),
}
SAFE={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer",
"Content-Security-Policy":"default-src 'none'; script-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"}

def recovery_router(*,api_prefix="/api"):
    prefix=local_url(api_prefix).rstrip("/")
    if not prefix or "?" in prefix or "#" in prefix:raise ValueError("Expected local API prefix")
    router=APIRouter(prefix="/breeze")
    root=files("pyweb").joinpath("templates","breeze_recovery")
    env=Environment(autoescape=select_autoescape(default=True))
    template=env.from_string(root.joinpath("form.html.tmpl").read_text(encoding="utf-8"))
    script=root.joinpath("form.js.tmpl").read_text(encoding="utf-8")
    @router.get("/recovery.js",include_in_schema=False)
    def javascript():return Response(script,media_type="text/javascript",headers=SAFE)
    def page(name):
        title,target,fields=FORMS[name]
        def view():return HTMLResponse(template.render(title=title,target=prefix+target,kind=name,fields=fields),headers=SAFE)
        return view
    for name in FORMS:router.add_api_route("/"+name,page(name),methods=["GET"],name="breeze."+name,include_in_schema=False)
    return router

def recovery_prefix(value='/api'):
    prefix=local_url(value).rstrip('/')
    if not prefix or '?' in prefix or '#' in prefix:raise ValueError('Expected local API prefix')
    return prefix

def recovery_names():
    return tuple(FORMS)

def recovery_form(name,*,api_prefix='/api'):
    title,target,fields=FORMS[name]
    return {'name':name,'title':title,'target':recovery_prefix(api_prefix)+target,'fields':tuple(fields)}

def recovery_selection(names):
    if not isinstance(names,(tuple,list)) or not names or len(names)>len(FORMS) or len(set(names))!=len(names) or not set(names)<=FORMS.keys():raise ValueError('Invalid form selection')
    return tuple(names)

def recovery_catalog(names=None,*,api_prefix='/api'):
    selected=recovery_names() if names is None else recovery_selection(names)
    return {n:recovery_form(n,api_prefix=api_prefix) for n in selected}

def recovery_fields(name,values):
    from collections.abc import Mapping
    fields=recovery_form(name)['fields']
    if not isinstance(values,Mapping) or set(values)!=set(fields) or any(not isinstance(v,str) or len(v)>2048 for v in values.values()):raise ValueError('Invalid form fields')
    return {k:values[k] for k in fields}

def recovery_missing_fields(name,values):
    from collections.abc import Mapping
    if not isinstance(values,Mapping):raise TypeError('Expected mapping')
    return tuple(k for k in recovery_form(name)['fields'] if k not in values or not isinstance(values[k],str) or not values[k].strip())

def recovery_route_paths(names=None):
    selected=recovery_names() if names is None else recovery_selection(names)
    return tuple('/breeze/'+n for n in selected)

def selected_recovery_router(names,*,api_prefix='/api'):
    selected=set(recovery_selection(names));source=recovery_router(api_prefix=recovery_prefix(api_prefix))
    router=APIRouter()
    for route in source.routes:
        if route.path=='/breeze/recovery.js' or route.path.rsplit('/',1)[-1] in selected:router.routes.append(route)
    return router

def recovery_route_report(router):
    paths={r.path for r in router.routes}
    return {'forms':tuple(n for n in FORMS if '/breeze/'+n in paths),'script':'/breeze/recovery.js' in paths}
