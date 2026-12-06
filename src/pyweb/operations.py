"""Opt-in operator dashboard. No job payloads, secrets, or request bodies are exposed."""
from fastapi import APIRouter, Depends, HTTPException
from starlette.responses import HTMLResponse
from sqlalchemy import select
from .queue import Job
from jinja2 import Environment

def operator_router(auth,queue,metrics,operator_ids):
    allowed=frozenset(operator_ids)
    router=APIRouter(prefix='/operations',tags=['operations'])
    def operator(user=Depends(auth.current_user)):
        if user['id'] not in allowed: raise HTTPException(403,'Operator access required')
        return user
    @router.get('/queues')
    def queues(user=Depends(operator)):
        with queue.db.transaction() as s:
            rows=s.scalars(select(Job).order_by(Job.id.desc()).limit(100))
            jobs=[{'id':j.id,'name':j.name,'state':j.state,'attempts':j.attempts} for j in rows]
        return {'counts':queue.stats(),'jobs':jobs}
    @router.post('/queues/{job_id}/retry')
    def retry(job_id:int,user=Depends(operator)):
        if not queue.retry(job_id): raise HTTPException(409,'Job is not failed')
        return {'status':'pending'}
    @router.get('/metrics')
    def request_metrics(user=Depends(operator)): return metrics.snapshot()
    @router.get('',response_class=HTMLResponse,include_in_schema=False)
    def dashboard():
        # No operational data until a bearer token is entered; no token persistence.
        return HTMLResponse('''<!doctype html><html lang="en"><meta charset="utf-8"><title>PyWeb Operations</title><style>body{font:16px system-ui;margin:3rem auto;max-width:960px;padding:1rem}input,button{padding:.6rem}pre{white-space:pre-wrap;background:#eee;padding:1rem}</style><h1>Operations</h1><label>Operator token <input id="token" type="password" autocomplete="off"></label> <button id="load">Refresh</button><h2>Queues</h2><pre id="queue"></pre><label>Failed job ID <input id="job" type="number" min="1"></label> <button id="retry">Retry</button><h2>Request metrics</h2><pre id="metrics"></pre><p id="error" role="alert"></p><script>const el=id=>document.getElementById(id);async function api(path,method='GET'){const r=await fetch(location.pathname.replace(/\\/$/,'')+path,{method,headers:{Authorization:'Bearer '+el('token').value},cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);return r.json()}async function refresh(){try{el('queue').textContent=JSON.stringify(await api('/queues'),null,2);el('metrics').textContent=JSON.stringify(await api('/metrics'),null,2);el('error').textContent=''}catch(e){el('queue').textContent='';el('metrics').textContent='';el('error').textContent=e.message}}el('load').onclick=refresh;el('retry').onclick=async()=>{try{await api('/queues/'+Number(el('job').value)+'/retry','POST');await refresh()}catch(e){el('error').textContent=e.message}};</script></html>''',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'})
    return router
