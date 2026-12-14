"""Server-rendered, policy-scoped administration views."""
from fastapi import APIRouter,Depends,HTTPException,Query
from fastapi.responses import HTMLResponse
from jinja2 import Environment,select_autoescape
from .nova_resources import AdminResources
from .nova_actions import RecordActions
SAFE={"Cache-Control":"no-store","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'; base-uri 'none'","X-Content-Type-Options":"nosniff"}
SHELL="""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{{ title }}</title></head><body><nav><a href="/admin/dashboard">Resources</a></nav><main><h1>{{ title }}</h1>{% if resources is defined %}<ul>{% for r in resources %}<li><a href="/admin/dashboard/{{ r.name }}">{{ r.name }}</a></li>{% endfor %}</ul>{% elif page is defined %}<table><thead><tr><th>ID</th>{% for field in fields %}<th>{{ field }}</th>{% endfor %}</tr></thead><tbody>{% for row in page.data %}<tr><td><a href="/admin/dashboard/{{ name }}/{{ row.id }}">{{ row.id }}</a></td>{% for field in fields %}<td>{{ row.fields[field] }}</td>{% endfor %}</tr>{% endfor %}</tbody></table>{% if page.next_after is not none %}<a href="?after={{ page.next_after }}">Next page</a>{% endif %}{% else %}<dl>{% for key,value in record.fields.items() %}<dt>{{ key }}</dt><dd>{{ value }}</dd>{% endfor %}</dl>{% endif %}</main></body></html>"""
def dashboard_router(service,current_user,authorize):
    if not isinstance(service,AdminResources) or not callable(authorize):raise TypeError("Explicit registry and operator policy required")
    router=APIRouter(prefix="/admin/dashboard",include_in_schema=False)
    actions=RecordActions(service,{})
    template=Environment(autoescape=select_autoescape(default=True)).from_string(SHELL)
    def permit(user):
        if authorize(user) is not True:raise HTTPException(403,"Denied",headers=SAFE)
    def render(title,**context):
        return HTMLResponse(template.render(title=title,**context),headers=SAFE)
    @router.get("")
    def index(user=Depends(current_user)):
        permit(user)
        return render("Administration",resources=service.list_resources(user))
    @router.get("/{name}")
    def listing(name:str,after:int=Query(0,ge=0),user=Depends(current_user)):
        permit(user)
        page=service.page(user,name,after=after)
        return render(name,name=name,page=page,fields=service.resources[name].fields)
    @router.get("/{name}/{identity}")
    def record(name:str,identity:int,user=Depends(current_user)):
        permit(user)
        return render(name+" record",record=actions.detail(user,name,identity))
    return router
