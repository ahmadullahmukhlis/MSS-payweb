"""Provider-verified SaaS feature decisions using existing billing authorization."""
import re
from itertools import islice
from .billing_advanced import StripeBilling,identifier,BillingError

class SaaSPlans:
    def __init__(self,billing,plans):
        if not isinstance(billing,StripeBilling):raise TypeError("StripeBilling required")
        self.billing=billing
        if not isinstance(plans,dict) or not 1<=len(plans)<=100:
            raise ValueError("Invalid plan catalog")
        self.plans={}
        for price,capabilities in plans.items():
            identifier(price,"price")
            if isinstance(capabilities,(str,bytes)):
                raise ValueError("Expected capability sequence")
            rows=tuple(islice(capabilities,101))
            if not 1<=len(rows)<=100 or any(not isinstance(c,str) for c in rows):
                raise ValueError("Invalid capability catalog")
            values=frozenset(rows)
            if len(values)!=len(rows):
                raise ValueError("Duplicate capability")
            if not values or len(values)>100 or any(not isinstance(c,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,99}",c) for c in values):raise ValueError("Invalid capability catalog")
            self.plans[price]=values
        if not 1<=len(self.plans)<=100:raise ValueError("Invalid plan catalog")

    def capabilities(self,principal,customer,subscription):
        self.billing._permit(principal,customer,"subscription_entitlements")
        row=self.billing._owned("/subscriptions",subscription,"sub",customer)
        if row.get("status") not in ("active","trialing"):return frozenset()
        items=row.get("items")
        if not isinstance(items,dict) or items.get("has_more") is not False or not isinstance(items.get("data"),list) or len(items["data"])>20:
            raise BillingError("Incomplete subscription items")
        result=set()
        for item in items["data"]:
            if not isinstance(item,dict) or not isinstance(item.get("price"),dict):raise BillingError("Invalid price")
            price=identifier(item["price"].get("id"),"price")
            quantity=item.get("quantity")
            if type(quantity) is int and quantity>0:result.update(self.plans.get(price,()))
        return frozenset(result)

    def allows(self,principal,customer,subscription,capability):
        return capability in self.capabilities(principal,customer,subscription)

def capability_selection(values,*,maximum=100):
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100:
        raise ValueError("Invalid capability selection")
    rows=tuple(islice(values,maximum+1))
    if not 1<=len(rows)<=maximum or any(not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,99}",v) for v in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid capability selection")
    return rows

def capability_catalog(plans):
    if not isinstance(plans,SaaSPlans):
        raise TypeError("Expected SaaS plans")
    return frozenset().union(*plans.plans.values())

def capability_decision(plans,principal,customer,subscription,required,*,mode="all"):
    wanted=capability_selection(required)
    if mode not in ("all","any") or not set(wanted)<=capability_catalog(plans):
        raise ValueError("Unknown capability or mode")
    granted=plans.capabilities(principal,customer,subscription)
    present=tuple(v for v in wanted if v in granted)
    return {"allowed":len(present)==len(wanted) if mode=="all" else bool(present),"granted":present,"missing":tuple(v for v in wanted if v not in granted)}

def require_capabilities(plans,principal,customer,subscription,required,*,mode="all"):
    result=capability_decision(plans,principal,customer,subscription,required,mode=mode)
    if not result["allowed"]:
        raise PermissionError("Subscription capability denied")
    return result

def capability_projection(plans,principal,customer,subscription,exposed):
    wanted=capability_selection(exposed)
    if not set(wanted)<=capability_catalog(plans):
        raise ValueError("Unknown capability")
    granted=plans.capabilities(principal,customer,subscription)
    return {v:v in granted for v in wanted}

def capability_authorized_operation(plans,principal,customer,subscription,required,operation,*,mode="all"):
    from .orm_tools import sync_call
    if not callable(operation):
        raise TypeError("Operation required")
    decision=require_capabilities(plans,principal,customer,subscription,required,mode=mode)
    return sync_call(operation,decision)

async def capability_authorized_async(plans,principal,customer,subscription,required,operation,*,mode="all"):
    from inspect import iscoroutinefunction
    import asyncio
    if not iscoroutinefunction(operation):
        raise TypeError("Async operation required")
    decision=await asyncio.to_thread(require_capabilities,plans,principal,customer,subscription,required,mode=mode)
    return await operation(decision)

def capability_plan_candidates(plans,required):
    wanted=set(capability_selection(required))
    if not wanted<=capability_catalog(plans):
        raise ValueError("Unknown capability")
    return tuple(sorted(price for price,values in plans.plans.items() if wanted<=values))

def capability_plan_difference(plans,before,after):
    if before not in plans.plans or after not in plans.plans:
        raise ValueError("Unknown plan")
    a,b=plans.plans[before],plans.plans[after]
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def capability_dependency(plans,resolve_context,required,*,mode="all"):
    from fastapi import Depends,HTTPException
    if not callable(resolve_context) or mode not in ("all","any"):
        raise ValueError("Invalid dependency")
    wanted=capability_selection(required)
    if not set(wanted)<=capability_catalog(plans):
        raise ValueError("Unknown capability")
    def guard(context=Depends(resolve_context)):
        if not isinstance(context,dict) or context.get("principal") is None or not all(isinstance(context.get(k),str) for k in ("customer","subscription")):
            raise HTTPException(401,"Authentication required",headers={"Cache-Control":"no-store"})
        try:
            return require_capabilities(plans,context["principal"],context["customer"],context["subscription"],wanted,mode=mode)
        except PermissionError:
            raise HTTPException(403,"Subscription capability denied",headers={"Cache-Control":"no-store"}) from None
    return guard
