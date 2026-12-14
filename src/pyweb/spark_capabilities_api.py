"""Opt-in browser capability inventory with no client-supplied billing identity."""
from fastapi import APIRouter,Depends,HTTPException,Response
from .spark_entitlements import SaaSPlans
from .spark_snapshots import CachedPlans
from .spark_route_guard import BillingContext
from .billing_advanced import identifier

def capabilities_router(plans,resolve_context,*,exposed):
    if not isinstance(plans,(SaaSPlans,CachedPlans)) or not callable(resolve_context):
        raise TypeError("Trusted entitlement service and resolver required")
    if not isinstance(exposed,(list,tuple)) or not 1<=len(exposed)<=100 or any(not isinstance(v,str) or not v or len(v)>100 for v in exposed) or len(set(exposed))!=len(exposed):
        raise ValueError("Explicit capability allowlist required")
    allowed=frozenset(exposed)
    router=APIRouter(prefix="/billing/capabilities")
    headers={"Cache-Control":"private, no-store"}
    @router.get("")
    def snapshot(response:Response,context=Depends(resolve_context)):
        response.headers.update(headers)
        if not isinstance(context,BillingContext) or context.principal is None:
            raise HTTPException(401,"Authentication required",headers=headers)
        try:
            identifier(context.customer,"cus");identifier(context.subscription,"sub")
            granted=plans.capabilities(context.principal,context.customer,context.subscription)
        except (ValueError,PermissionError):raise HTTPException(403,"Access denied",headers=headers) from None
        return {"capabilities":{name:name in granted for name in sorted(allowed)}}
    return router
