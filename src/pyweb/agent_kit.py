"""Owner-scoped agent runs built on the existing typed agent registry."""
from fastapi import APIRouter, Depends, HTTPException, Response, Path, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .agent_run_inventory import run_page, delete_run, run_counts
from .agent_run_cancel import cancel_pending_run
from typing import Literal

class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(min_length=1, max_length=2000)

    @field_validator('question')
    @classmethod
    def nonblank(cls,value):
        if not value.strip():raise ValueError('Question must not be blank')
        try: value.encode("utf-8")
        except UnicodeEncodeError:raise ValueError("Question must be valid UTF-8") from None
        return value

SAFE = {"Cache-Control": "no-store"}

def agent_kit_router(auth, registry, runs, admit):
    if not callable(admit):
        raise TypeError("Admission policy required")
    router = APIRouter(prefix="/agent-kit")
    def owner_for(user):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required",headers=SAFE)
        return str(uid)

    @router.post("/runs", status_code=201)
    def run(data: Question, response: Response, user=Depends(auth.current_user)):
        owner=owner_for(user)
        if admit(user) is not True:
            raise HTTPException(429, "Agent admission denied", headers=SAFE)
        identity = runs.start(owner)
        if not runs.claim(owner, identity):
            raise HTTPException(409, "Run unavailable", headers=SAFE)
        try:
            answer = registry.run(user, data.question)
            if not isinstance(answer, str) or len(answer.encode("utf-8")) > 12000:
                raise ValueError("Invalid answer")
            if not runs.finish(owner, identity, {"answer": answer}):
                raise RuntimeError("Run completion unavailable")
        except Exception:
            runs.finish(owner, identity, {"error": "Agent unavailable"}, failed=True)
            raise HTTPException(502, "Agent unavailable", headers=SAFE) from None
        response.headers.update(SAFE)
        return {"id": identity, "state": "completed"}

    @router.get("/runs")
    def listing(response: Response, after: str | None = Query(None, pattern=r"^[a-f0-9]{32}$"),
                limit: int = Query(50, ge=1, le=100),
                state: Literal["pending","running","completed","failed"] | None = None,
                updated_since: int | None = Query(None,ge=0,lt=2**63),
                updated_before: int | None = Query(None,ge=0,lt=2**63),
                descending: bool = False,
                user=Depends(auth.current_user)):
        response.headers.update(SAFE)
        filters={} if updated_since is None else {"updated_since":updated_since}
        if updated_before is not None:
            if updated_since is not None and updated_since>=updated_before:
                raise HTTPException(422,"Invalid updated window",headers=SAFE)
            filters["updated_before"]=updated_before
        if descending:filters["descending"]=True
        return run_page(runs,owner_for(user),after=after,limit=limit,state=state,**filters)

    @router.post("/runs/{identity}/cancel")
    def cancel(response: Response, identity: str = Path(pattern=r"^[a-f0-9]{32}$"),
               user=Depends(auth.current_user)):
        owner=owner_for(user)
        if not cancel_pending_run(runs,owner,identity):
            if runs.get(owner,identity) is None:
                raise HTTPException(404,"Run not found",headers=SAFE)
            raise HTTPException(409,"Run is not pending",headers=SAFE)
        response.headers.update(SAFE)
        return {"id":identity,"state":"failed"}

    @router.delete("/runs/{identity}",status_code=204)
    def remove(identity: str = Path(pattern=r"^[a-f0-9]{32}$"),
               user=Depends(auth.current_user)):
        owner=owner_for(user)
        if not delete_run(runs,owner,identity):
            if runs.get(owner,identity) is None:
                raise HTTPException(404,"Run not found",headers=SAFE)
            raise HTTPException(409,"Run is not terminal",headers=SAFE)
        return Response(status_code=204,headers=SAFE)

    @router.get("/runs/summary")
    def summary(response:Response,include_empty:bool=False,updated_since:int|None=Query(None,ge=0,lt=2**63),updated_before:int|None=Query(None,ge=0,lt=2**63),user=Depends(auth.current_user)):
        response.headers.update(SAFE)
        owner=owner_for(user)
        if updated_since is not None and updated_before is not None and updated_since>=updated_before:
            raise HTTPException(422,"Invalid updated window",headers=SAFE)
        filters={}
        if updated_since is not None:filters["updated_since"]=updated_since
        if updated_before is not None:filters["updated_before"]=updated_before
        counts=run_counts(runs,owner,**filters)
        if include_empty:
            counts={state:counts.get(state,0) for state in ("pending","running","completed","failed")}
        return {"counts":counts}

    @router.get("/runs/{identity}")
    def status(response: Response, identity: str = Path(pattern=r"^[a-f0-9]{32}$"),
               user=Depends(auth.current_user)):
        owner = owner_for(user)
        result = runs.get(owner, identity)
        if result is None:
            raise HTTPException(404, "Run not found", headers=SAFE)
        response.headers.update(SAFE)
        return {"id": identity, **result}

    return router
