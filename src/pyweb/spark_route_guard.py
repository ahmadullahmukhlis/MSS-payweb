"""Authorize subscription capabilities using a trusted billing identity resolver."""
from dataclasses import dataclass
import re
from fastapi import Depends,HTTPException
from .spark_entitlements import SaaSPlans
from .spark_snapshots import CachedPlans
from .billing_advanced import identifier

@dataclass(frozen=True)
class BillingContext:
    principal:object
    customer:str
    subscription:str

def require_capabilities(plans,resolve_context,*capabilities):
    if not isinstance(plans,(SaaSPlans,CachedPlans)) or not callable(resolve_context):
        raise TypeError("Entitlement service and trusted resolver required")
    if not 1<=len(capabilities)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,99}",v) for v in capabilities):
        raise ValueError("Explicit capabilities required")
    wanted=frozenset(capabilities)
    if len(wanted)!=len(capabilities):raise ValueError("Duplicate capability")
    def guard(context=Depends(resolve_context)):
        headers={"Cache-Control":"no-store"}
        if not isinstance(context,BillingContext) or context.principal is None:
            raise HTTPException(403,"Subscription access denied",headers=headers)
        try:
            identifier(context.customer,"cus");identifier(context.subscription,"sub")
            granted=plans.capabilities(context.principal,context.customer,context.subscription)
        except (ValueError,PermissionError):
            raise HTTPException(403,"Subscription access denied",headers=headers) from None
        if not wanted<=granted:
            raise HTTPException(403,"Subscription access denied",headers=headers)
        return context
    return guard
