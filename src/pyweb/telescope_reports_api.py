"""Opt-in diagnostic report endpoints using exact resource authorization."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .telescope_query_budget import query_budget,query_budget_audit
from .telescope_slo import request_slo,slo_route_batch,slo_route_summary
from .telescope_trace import TraceReader,trace_query_page
from .telescope_trace_summary import trace_summary,trace_summaries
from pydantic import BaseModel,ConfigDict,Field
from .orm_tools import sync_call

class BudgetAuditInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    budgets:dict[str,int]=Field(min_length=1,max_length=100)
    minutes:int=Field(default=60,ge=1,le=1440)
    maximum_rate:float=Field(default=.05,ge=0,le=1)
    minimum_requests:int=Field(default=1,ge=1,le=1000000)
from .telescope_request_detail import request_detail

def reports_router(db,current_user,authorize):
    if not callable(current_user) or not callable(authorize):raise TypeError("Explicit policies required")
    router=APIRouter(prefix="/telescope/reports")
    headers={"Cache-Control":"private, no-store"}
    def permit(u,a,k):
        return u is not None and sync_call(authorize,u,a,k) is True
    def run(response,fn):
        response.headers.update(headers)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Report denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid report",headers=headers) from None
    @router.post("/query-budget/audit")
    def audit(data:BudgetAuditInput,response:Response,user=Depends(current_user)):
        return run(response,lambda:query_budget_audit(db,user,data.budgets,
            lambda u,r:permit(u,"query_budget",r),minutes=data.minutes,
            maximum_rate=data.maximum_rate,minimum_requests=data.minimum_requests))

    @router.get("/traces/summary")
    def summaries(response:Response,correlations:list[str]=Query(min_length=1,max_length=100),
                  start:int|None=Query(None,ge=0,lt=2**63),
                  end:int|None=Query(None,ge=0,lt=2**63),
                  kinds:list[str]|None=Query(None,max_length=100),user=Depends(current_user)):
        return run(response,lambda:trace_summaries(db,user,correlations,
            lambda u,c:permit(u,"trace_summary",c),start=start,end=end,kinds=kinds))

    @router.get("/query-budget")
    def queries(response:Response,route:str=Query(min_length=1,max_length=255),threshold:int=Query(20,ge=0,le=1000000),minutes:int=Query(60,ge=1,le=1440),user=Depends(current_user)):
        return run(response,lambda:query_budget(db,user,route,lambda u,r:permit(u,"query_budget",r),threshold=threshold,minutes=minutes))
    @router.get("/slo")
    def slo(response:Response,route:str=Query(min_length=1,max_length=255),minutes:int=Query(60,ge=1,le=1440),latency_ms:int=Query(500,ge=1,le=3600000),target_basis_points:int=Query(9900,ge=1,le=10000),user=Depends(current_user)):
        if not permit(user,"slo",route):raise HTTPException(403,"Report denied",headers=headers)
        return run(response,lambda:request_slo(db,route=route,minutes=minutes,latency_ms=latency_ms,target_basis_points=target_basis_points))
    @router.get("/slo/fleet")
    def fleet_slo(response:Response,routes:list[str]=Query(min_length=1,max_length=100),
                  minutes:int=Query(60,ge=1,le=1440),latency_ms:int=Query(500,ge=1,le=3600000),
                  target_basis_points:int=Query(9900,ge=1,le=10000),
                  minimum_samples:int=Query(1,ge=1,le=1000000),
                  method:str|None=Query(None),user=Depends(current_user)):
        def report():
            rows=slo_route_batch(db,routes,actor=user,authorize=lambda u,r:permit(u,"slo",r),
                                 minutes=minutes,latency_ms=latency_ms,target_basis_points=target_basis_points,
                                 minimum_samples=minimum_samples,method=method)
            return {"routes":rows,"summary":slo_route_summary(rows)}
        return run(response,report)

    @router.get("/traces/{correlation}/events")
    def events(correlation:str,response:Response,after:int=Query(0,ge=0,lt=2**63),
               limit:int=Query(100,ge=1,le=500),kinds:list[str]|None=Query(None,max_length=100),
               outcome:str|None=Query(None),minimum_ms:int=Query(0,ge=0,le=3600000),
               start:int|None=Query(None,ge=0,lt=2**63),end:int|None=Query(None,ge=0,lt=2**63),
               user=Depends(current_user)):
        reader=TraceReader(db,lambda u,c:permit(u,"request_detail",c))
        return run(response,lambda:trace_query_page(reader,user,correlation,after=after,limit=limit,
                    kinds=kinds,outcome=outcome,minimum_ms=minimum_ms,start=start,end=end))

    @router.get("/traces/{correlation}/summary")
    def summary(correlation:str,response:Response,user=Depends(current_user)):
        return run(response,lambda:trace_summary(db,user,correlation,lambda u,c:permit(u,"trace_summary",c)))
    @router.get("/traces/{correlation}/request")
    def detail(correlation:str,response:Response,after:int=Query(0,ge=0,lt=2**63),limit:int=Query(100,ge=1,le=500),user=Depends(current_user)):
        return run(response,lambda:request_detail(db,user,correlation,lambda u,c:permit(u,"request_detail",c),after=after,limit=limit))
    return router
