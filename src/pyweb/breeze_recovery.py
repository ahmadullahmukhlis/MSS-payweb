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
