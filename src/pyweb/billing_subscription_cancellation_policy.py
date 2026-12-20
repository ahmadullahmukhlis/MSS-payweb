from fastapi import APIRouter,Depends,HTTPException,Response
from .billing import Subscription
def cancellation_router(auth,checkout,customer_for,authorize):
    router=APIRouter(prefix="/billing")
    @router.post("/subscriptions/{identity}/cancel")
    def cancel(identity:str,response:Response,user=Depends(auth.current_user)):
        customer=customer_for(user)
        if not customer:raise HTTPException(404,"Subscription unavailable")
        with auth.db.transaction() as s:
            row=s.get(Subscription,identity)
            if row is None or row.customer!=customer or authorize(user,row) is not True:raise HTTPException(404,"Subscription unavailable")
        status=checkout.cancel(identity)
        response.headers["Cache-Control"]="no-store"
        return {"id":identity,"provider_status":status}
    return router

def validate_identity(identity):
    if not isinstance(identity,str) or not 1<=len(identity)<=255 or any(ord(c)<=32 or ord(c)==127 for c in identity):
        raise ValueError("Invalid subscription identity")
    return identity

def validate_statuses(statuses):
    if not isinstance(statuses,(tuple,list)) or not 1<=len(statuses)<=10 or any(s not in ("active","trialing","past_due","unpaid","incomplete","paused") for s in statuses):
        raise ValueError("Invalid cancellation states")
    return tuple(dict.fromkeys(statuses))

def cancellation_eligible(status,*,statuses=("active","trialing","past_due")):
    return status in validate_statuses(statuses)

def owned_subscription(auth,user,identity,*,customer_for,authorize):
    validate_identity(identity)
    if user is None or not callable(customer_for) or not callable(authorize):
        raise PermissionError("Subscription unavailable")
    customer=customer_for(user)
    if not isinstance(customer,str) or not customer:
        raise PermissionError("Subscription unavailable")
    with auth.db.transaction() as s:
        row=s.get(Subscription,identity)
        if row is None or row.customer!=customer or authorize(user,row) is not True:
            raise PermissionError("Subscription unavailable")
        return {"id":identity,"status":row.status}

def cancellation_preview(auth,user,identity,*,customer_for,authorize,statuses=("active","trialing","past_due")):
    statuses=validate_statuses(statuses)
    row=owned_subscription(auth,user,identity,customer_for=customer_for,authorize=authorize)
    return {**row,"eligible":cancellation_eligible(row["status"],statuses=statuses)}

def require_eligible(preview):
    if preview.get("eligible") is not True:
        raise ValueError("Subscription is not eligible")
    return preview

def validate_confirmation(identity,confirmation):
    if validate_identity(identity)!=confirmation:
        raise ValueError("Cancellation confirmation mismatch")
    return identity

def cancellation_result(identity,status):
    validate_identity(identity)
    if not isinstance(status,str) or not 1<=len(status)<=64 or any(ord(c)<32 or ord(c)==127 for c in status):
        raise ValueError("Invalid provider status")
    return {"id":identity,"provider_status":status}

def cancel_confirmed(auth,checkout,user,identity,*,confirmation,customer_for,authorize,statuses=("active","trialing","past_due")):
    validate_confirmation(identity,confirmation)
    require_eligible(cancellation_preview(auth,user,identity,customer_for=customer_for,authorize=authorize,statuses=statuses))
    return cancellation_result(identity,checkout.cancel(identity))

def cancellation_response(result):
    from starlette.responses import JSONResponse
    return JSONResponse(cancellation_result(result["id"],result["provider_status"]),headers={"Cache-Control":"no-store"})
