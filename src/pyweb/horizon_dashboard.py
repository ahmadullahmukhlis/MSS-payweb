"""Read-only operator dashboard over existing queue telemetry."""
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from fastapi.responses import HTMLResponse
from jinja2 import Environment,select_autoescape
from .queue_backlog_observability import snapshot
from .queue_supervision import WorkerRegistry
from .queue_history import history
from .horizon_alerts import evaluate
from .orm_tools import sync_call
SAFE={"Cache-Control":"no-store","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'; base-uri 'none'","X-Content-Type-Options":"nosniff"}
TEMPLATE="""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Queue operations</title></head><body>
<h1>Queue operations</h1><p>Ready wait: {{ report.backlog.oldest_ready_age_seconds }} seconds</p>
<p>Expired leases: {{ report.backlog.expired_leases }}</p><p>Active workers: {{ report.workers.active }}</p>
<h2>Job states</h2><dl>{% for name,count in report.backlog.counts|dictsort %}<dt>{{ name }}</dt><dd>{{ count }}</dd>{% endfor %}</dl>
<h2>Attempt history</h2>{% if report.history %}<p>Attempts: {{ report.history.attempts }}</p><p>Average runtime (ms): {{ report.history.average_runtime_ms }}</p>
<p>Alerts: {{ report.alerts.alerts|join(', ') or 'None' }}</p>{% else %}<p>History disabled.</p>{% endif %}</body></html>"""
def dashboard_router(queue,current_user,authorize):
    if not callable(current_user) or not callable(authorize):raise TypeError("Explicit operator policy required")
    router=APIRouter(prefix="/horizon")
    template=Environment(autoescape=select_autoescape(default=True)).from_string(TEMPLATE)
    def report(user,minutes):
        if type(minutes) is not int or not 1<=minutes<=1440:raise HTTPException(422,'Invalid history window',headers=SAFE)
        if user is None or sync_call(authorize,user,"dashboard") is not True:raise HTTPException(403,"Access denied",headers=SAFE)
        result={"backlog":snapshot(queue),"workers":WorkerRegistry(queue.db).summary() if queue.supervision_enabled else {"active":0,"enabled":False},"history":None,"alerts":None}
        if queue.history_enabled:
            result["history"]=history(queue.db,minutes=minutes)
            result["alerts"]=evaluate(result["history"])
        return result
    @router.get("/metrics")
    def metrics(response:Response,minutes:int=Query(60,ge=1,le=1440),user=Depends(current_user)):
        response.headers.update(SAFE)
        return report(user,minutes)
    @router.get("",response_class=HTMLResponse,include_in_schema=False)
    def page(minutes:int=Query(60,ge=1,le=1440),user=Depends(current_user)):
        return HTMLResponse(template.render(report=report(user,minutes)),headers=SAFE)
    return router
