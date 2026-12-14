from fastapi import APIRouter,Depends,Response,HTTPException
from sqlalchemy import select
from .billing import Subscription
def subscription_router(auth,customer_for):
    router=APIRouter(prefix="/billing")
    @router.get("/subscriptions")
    def listing(response:Response,after:str="",limit:int=50,user=Depends(auth.current_user)):
        if not 1<=limit<=100 or len(after)>255:raise HTTPException(422,"Invalid page")
        customer=customer_for(user)
        if not customer:raise HTTPException(404,"Billing customer unavailable")
        with auth.db.transaction() as s:
            rows=list(s.scalars(select(Subscription).where(Subscription.customer==customer,Subscription.id>after).order_by(Subscription.id).limit(limit+1)))
            items=[{"id":row.id,"status":row.status,"event_time":row.event_time} for row in rows[:limit]]
        response.headers["Cache-Control"]="no-store"
        return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}
    return router
