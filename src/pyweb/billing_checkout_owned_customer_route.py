from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field
import hashlib
class CheckoutInput(BaseModel):
    plan:str=Field(min_length=1,max_length=100)
    request_id:str=Field(min_length=16,max_length=100)
def checkout_router(auth,checkout,customer_for,allowed_plan):
    router=APIRouter(prefix="/billing")
    @router.post("/checkout")
    def create(data:CheckoutInput,response:Response,user=Depends(auth.current_user)):
        customer=customer_for(user)
        if not customer or allowed_plan(user,data.plan) is not True:raise HTTPException(403,"Checkout unavailable")
        key=hashlib.sha256((str(user["id"])+":"+data.request_id).encode()).hexdigest()
        result=checkout.create(data.plan,customer,key)
        response.headers["Cache-Control"]="no-store"
        return result
    return router
