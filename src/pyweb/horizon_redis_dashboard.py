"""Read-only Horizon Redis fleet dashboard with explicit queue access."""
from fastapi import APIRouter,Depends,HTTPException,Query
from fastapi.responses import HTMLResponse
from jinja2 import Environment,select_autoescape
from .horizon_redis_reports import _registry,redis_fleet_report,COUNTS
from .orm_tools import sync_call

SAFE={"Cache-Control":"private, no-store",
      "Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
      "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"}
TEMPLATE="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Redis queue operations</title></head><body><main>
<h1>Redis queue operations</h1>
<form method="get">
<fieldset><legend>Queues</legend>
{% for name in available %}<label><input type="checkbox" name="names" value="{{ name }}" {% if name in selected %}checked{% endif %}>{{ name }}</label> {% endfor %}
</fieldset>
<fieldset><legend>Health thresholds</legend>
<label>Expired leases <input type="number" name="max_expired" min="0" max="1000000" value="{{ limits.max_expired }}" required></label>
<label>Due jobs <input type="number" name="max_due" min="0" max="1000000" value="{{ limits.max_due }}" required></label>
<label>Oldest due age (ms) <input type="number" name="max_due_ms" min="0" max="86400000" value="{{ limits.max_due_ms }}" required></label>
</fieldset><button type="submit">Refresh report</button></form>
<h2>Fleet status: {{ 'Healthy' if report.healthy else 'Threshold exceeded' }}</h2>
<p>Oldest due job: {{ report.oldest_due_ms }} ms. Each queue has its own snapshot time.</p>
<table><caption>Redis job inventory and health</caption><thead><tr><th scope="col">Queue</th>
{% for key in columns %}<th scope="col">{{ key|capitalize }}</th>{% endfor %}
<th scope="col">Oldest due (ms)</th><th scope="col">Snapshot (Unix ms)</th><th scope="col">Health</th></tr></thead><tbody>
{% for name,row in report.queues.items() %}<tr><th scope="row">{{ name }}</th>
{% for key in columns %}<td>{{ row.metrics[key] }}</td>{% endfor %}
<td>{{ row.metrics.oldest_due_ms }}</td><td>{{ row.metrics.timestamp_ms }}</td>
<td>{{ 'Healthy' if row.healthy else row.exceeded|join(', ') }}</td></tr>{% endfor %}
</tbody><tfoot><tr><th scope="row">Total</th>{% for key in columns %}<td>{{ report.totals[key] }}</td>{% endfor %}
<td>{{ report.oldest_due_ms }}</td><td>Independent snapshots</td><td>{{ 'Healthy' if report.healthy else 'Check queues' }}</td>
</tr></tfoot></table>
<p>This report is read-only. Terminal counts include retained completed, failed and cancelled jobs.</p>
</main></body></html>"""

def redis_dashboard_router(queues,current_user,authorize):
    registry=_registry(queues)
    if not callable(current_user) or not callable(authorize):raise TypeError("Trusted operator policies required")
    router=APIRouter(prefix="/horizon/redis")
    template=Environment(autoescape=select_autoescape(default=True)).from_string(TEMPLATE)

    @router.get("/dashboard",response_class=HTMLResponse,include_in_schema=False)
    def dashboard(names:list[str]|None=Query(None,max_length=100),
                  max_expired:int=Query(0,ge=0,le=1000000),max_due:int=Query(1000,ge=0,le=1000000),
                  max_due_ms:int=Query(60000,ge=0,le=86400000),user=Depends(current_user)):
        limits=dict(max_expired=max_expired,max_due=max_due,max_due_ms=max_due_ms)
        try:
            if user is None:raise PermissionError()
            available=tuple(n for n in registry if sync_call(authorize,user,"metrics",n,None) is True)
            if not available:raise PermissionError()
            selected=tuple(available if names is None else names)
            if not selected or len(set(selected))!=len(selected):raise ValueError("Invalid selection")
            if any(n not in available for n in selected):raise PermissionError()
            report=redis_fleet_report(registry,user,authorize,selected,**limits)
        except PermissionError:raise HTTPException(403,"Report denied",headers=SAFE) from None
        except ValueError:raise HTTPException(422,"Invalid report",headers=SAFE) from None
        except Exception:raise HTTPException(503,"Redis dashboard unavailable",headers=SAFE) from None
        return HTMLResponse(template.render(available=available,selected=selected,report=report,
                                             limits=limits,columns=COUNTS),headers=SAFE)
    return router
