"""Opt-in asynchronous agent runs backed by the durable SQL queue."""
import re,secrets,time
from fastapi import APIRouter,Depends,HTTPException,Response
from .agent_kit import Question,SAFE
from .persistent_agent_runs import AgentRun,AgentRuns
from .queue import Queue

def enqueue_run(runs,queue,job_name,user,question,admit):
    if not isinstance(runs,AgentRuns) or not isinstance(queue,Queue) or runs.db is not queue.db:
        raise TypeError("Agent runs and queue must share one database")
    uid=user.get("id") if isinstance(user,dict) else None
    if type(uid) is not int or not 1<=uid<2**63 or admit(user) is not True:
        raise PermissionError("Agent admission denied")
    if not isinstance(question,str) or not 1<=len(question)<=2000 or not question.strip():
        raise ValueError("Invalid question")
    identity=secrets.token_hex(16);owner=str(uid)
    with runs.db.transaction() as s:
        s.add(AgentRun(id=identity,owner=owner,state="pending",updated=int(time.time())))
        queue.dispatch(job_name,{"owner":owner,"id":identity,"question":question},session=s)
    return identity

def agent_job(runs,registry,resolve_principal,admit):
    """A claimed run executes at most once; crashed running runs require reconciliation."""
    if not isinstance(runs,AgentRuns) or not callable(resolve_principal) or not callable(admit):
        raise TypeError("Trusted owner resolver and policy required")
    def handle(payload):
        if not isinstance(payload,dict) or set(payload)!={"owner","id","question"}:raise ValueError("Invalid run job")
        owner,identity,question=payload["owner"],payload["id"],payload["question"]
        if not isinstance(owner,str) or not re.fullmatch(r"[1-9][0-9]{0,18}",owner) or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity) or int(owner)>=2**63 or not isinstance(question,str) or not 1<=len(question)<=2000 or not question.strip():raise ValueError("Invalid run job")
        if not runs.claim(owner,identity):return
        try:
            principal=resolve_principal(int(owner))
            if not isinstance(principal,dict) or type(principal.get("id")) is not int or str(principal.get("id"))!=owner or admit(principal) is not True:raise PermissionError("Admission denied")
            answer=registry.run(principal,question)
            if not isinstance(answer,str) or len(answer.encode("utf-8"))>12000:raise ValueError("Invalid answer")
            if not runs.finish(owner,identity,{"answer":answer}):raise RuntimeError("Run completion unavailable")
        except Exception:
            if not runs.finish(owner,identity,{"error":"Agent unavailable"},failed=True):
                raise RuntimeError("Agent failure could not be recorded") from None
    return handle

def queued_agent_router(auth,runs,queue,job_name,admit):
    if not callable(admit):raise TypeError("Admission policy required")
    router=APIRouter(prefix="/agent-kit/queued")
    @router.post("/runs",status_code=202)
    def submit(data:Question,response:Response,user=Depends(auth.current_user)):
        try:identity=enqueue_run(runs,queue,job_name,user,data.question,admit)
        except PermissionError:raise HTTPException(403,"Agent admission denied",headers=SAFE) from None
        response.headers.update(SAFE)
        return {"id":identity,"state":"pending"}
    return router
