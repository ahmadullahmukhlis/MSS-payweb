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
