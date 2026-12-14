"""Authorized metadata-only diagnostic inventory and correlation lookup."""
import time
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from fastapi.responses import HTMLResponse
from sqlalchemy import select,func
from jinja2 import Environment,select_autoescape
from .watchers import WatcherEntry
from .telescope_trace import TraceReader
from .watcher_hooks import ACTIONS
SAFE={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'; base-uri 'none'"}
def aggregates(db,minutes):
    if type(minutes) is not int or not 1<=minutes<=1440:raise ValueError("Invalid interval")
    now=int(time.time())
    with db.transaction() as s:
        rows=s.execute(select(WatcherEntry.kind,WatcherEntry.outcome,func.count(),func.avg(WatcherEntry.duration_ms))
           .where(WatcherEntry.recorded>now-minutes*60,WatcherEntry.recorded<=now)
           .group_by(WatcherEntry.kind,WatcherEntry.outcome)).all()
    return [{"kind":k,"outcome":o,"count":n,"average_ms":round(float(avg or 0),2)} for k,o,n,avg in rows if k in ACTIONS and o in ("ok","error")]
def telescope_router(watchers,current_user,authorize):
    if not callable(authorize):raise TypeError("Policy required")
    router=APIRouter(prefix="/telescope")
    trace=TraceReader(watchers.db,lambda u,c:authorize(u,"trace",c))
    def permit(user,action):
        if authorize(user,action,None) is not True:raise HTTPException(403,"Denied",headers=SAFE)
    @router.get("/entries")
    def entries(response:Response,kind:str|None=None,before:int|None=Query(None,gt=0,lt=2**63),limit:int=Query(50,ge=1,le=100),slow:bool=False,user=Depends(current_user)):
        permit(user,"entries");response.headers.update(SAFE)
        try:return watchers.listing(kind=kind,before=before,limit=limit,slow=slow)
        except ValueError:raise HTTPException(422,"Invalid filter",headers=SAFE) from None
    @router.get("/traces/{correlation}")
    def timeline(correlation:str,response:Response,after:int=Query(0,ge=0),limit:int=Query(100,ge=1,le=500),user=Depends(current_user)):
        response.headers.update(SAFE)
        try:return trace.get(user,correlation,after=after,limit=limit)
        except PermissionError:raise HTTPException(403,"Denied",headers=SAFE) from None
        except ValueError:raise HTTPException(422,"Invalid trace",headers=SAFE) from None
    @router.get("",response_class=HTMLResponse,include_in_schema=False)
    def page(user=Depends(current_user)):
        permit(user,"dashboard")
        template=Environment(autoescape=select_autoescape(default=True)).from_string("<!doctype html><html lang='en'><meta charset='utf-8'><title>Diagnostics</title><h1>Diagnostics: last hour</h1><table><tr><th>Kind</th><th>Outcome</th><th>Count</th><th>Mean ms</th></tr>{% for r in rows %}<tr><td>{{ r.kind }}</td><td>{{ r.outcome }}</td><td>{{ r.count }}</td><td>{{ r.average_ms }}</td></tr>{% endfor %}</table></html>")
        return HTMLResponse(template.render(rows=aggregates(watchers.db,60)),headers=SAFE)
    return router
