"""Opt-in HTTP ingress for the existing verified transaction projection."""
from fastapi import APIRouter,Request,HTTPException
from starlette.concurrency import run_in_threadpool
from .paddle_payments import Payments
def payment_router(service):
    if not isinstance(service,Payments):raise TypeError("Payments service required")
    router=APIRouter(prefix="/billing/paddle")
    @router.post("/transaction-webhook")
    async def receive(request:Request):
        signatures=request.headers.getlist("Paddle-Signature")
        if len(signatures)!=1:raise HTTPException(400,"Invalid signature")
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>1048576:raise HTTPException(413,"Event too large")
            body.extend(chunk)
        try:processed=await run_in_threadpool(service.handle,bytes(body),signatures[0])
        except (ValueError,TypeError,KeyError,RecursionError):raise HTTPException(400,"Invalid event") from None
        return {"received":True,"processed":processed}
    return router
