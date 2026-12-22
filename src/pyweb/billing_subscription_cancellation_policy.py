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

def cancellation_policy_document(statuses):
    return {"eligible_statuses":validate_statuses(statuses)}

def cancellation_preview_digest(preview):
    import hashlib,json
    if not isinstance(preview,dict) or set(preview)!={"id","status","eligible"} or type(preview["eligible"]) is not bool:raise ValueError("Invalid preview")
    validate_identity(preview["id"])
    return hashlib.sha256(json.dumps(preview,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def cancellation_review(auth,user,identity,*,customer_for,authorize,statuses=("active","trialing","past_due")):
    preview=cancellation_preview(auth,user,identity,customer_for=customer_for,authorize=authorize,statuses=statuses)
    return {"preview":preview,"digest":cancellation_preview_digest(preview),"policy":cancellation_policy_document(statuses)}

def cancellation_review_confirm(auth,user,identity,expected,*,customer_for,authorize,statuses=("active","trialing","past_due")):
    import hmac
    review=cancellation_review(auth,user,identity,customer_for=customer_for,authorize=authorize,statuses=statuses)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(expected,review["digest"]):raise ValueError("Subscription state changed")
    return require_eligible(review["preview"])

def cancellation_review_batch(auth,user,identities,*,customer_for,authorize,statuses=("active","trialing","past_due")):
    from itertools import islice
    if isinstance(identities,(str,bytes)):raise ValueError("Invalid selection")
    rows=tuple(islice(identities,101))
    if len(rows)>100 or len(set(rows))!=len(rows):raise ValueError("Invalid selection")
    return {i:cancellation_review(auth,user,i,customer_for=customer_for,authorize=authorize,statuses=statuses) for i in rows}

def cancellation_review_summary(reviews):
    return {"eligible":tuple(k for k,v in reviews.items() if v["preview"]["eligible"]),"ineligible":tuple(k for k,v in reviews.items() if not v["preview"]["eligible"])}

def cancellation_review_changes(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Subscription inventory changed")
    return {k:{"previous":previous[k]["preview"]["status"],"current":current[k]["preview"]["status"]} for k in previous if previous[k]["digest"]!=current[k]["digest"]}

def cancellation_status_compare(local,provider):
    if not all(isinstance(v,str) and 1<=len(v)<=64 for v in (local,provider)):raise ValueError("Invalid status")
    return {"local":local,"provider":provider,"matches":local==provider,"cancelled":provider in ("canceled","cancelled")}

def cancellation_review_response(review):
    from starlette.responses import JSONResponse
    return JSONResponse(review,headers={"Cache-Control":"no-store"})

def cancellation_preview_router(auth,customer_for,authorize,*,statuses=("active","trialing","past_due")):
    statuses=validate_statuses(statuses);router=APIRouter(prefix="/billing")
    @router.get("/subscriptions/{identity}/cancellation-preview")
    def preview(identity:str,user=Depends(auth.current_user)):
        try:return cancellation_review_response(cancellation_review(auth,user,identity,customer_for=customer_for,authorize=authorize,statuses=statuses))
        except (ValueError,PermissionError):raise HTTPException(404,"Subscription unavailable") from None
    return router
