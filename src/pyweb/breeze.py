"""Minimal session-authenticated browser starter using the existing Auth API."""
from fastapi import APIRouter
from starlette.responses import HTMLResponse,Response
from importlib.resources import files
from .inertia import local_url

def breeze_router(*,api_prefix="/api"):
    prefix=local_url(api_prefix).rstrip("/")
    if not prefix or "?" in prefix or "#" in prefix:
        raise ValueError("Expected local API prefix")
    router=APIRouter(prefix="/breeze")
    security={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
        "Content-Security-Policy":"default-src 'none'; script-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"}
    from jinja2 import Environment,select_autoescape
    root=files("pyweb").joinpath("templates","breeze")
    env=Environment(autoescape=select_autoescape(default=True))
    template=env.from_string(root.joinpath("login.html.tmpl").read_text(encoding="utf-8"))
    script=root.joinpath("session.js.tmpl").read_text(encoding="utf-8")
    @router.get("/login",include_in_schema=False)
    def login():return HTMLResponse(template.render(api_prefix=prefix),headers=security)
    @router.get("/session.js",include_in_schema=False)
    def client():return Response(script,media_type="text/javascript",headers=security)
    return router
