from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field,ConfigDict
class QueryInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    question:str=Field(min_length=1,max_length=2000)
    limit:int=Field(default=3,ge=1,le=20)
def rag_router(auth,service,admit):
    router=APIRouter(prefix="/ai")
    @router.post("/collections/{collection}/query")
    def query(collection:str,data:QueryInput,response:Response,user=Depends(auth.current_user)):
        if len(collection)>120:raise HTTPException(422,"Invalid collection")
        if admit(user,collection) is not True:raise HTTPException(429,"Query admission denied")
        try:result=service.answer(user,collection,data.question,data.limit)
        except PermissionError:raise HTTPException(404,"Collection unavailable") from None
        except (ValueError,RuntimeError):raise HTTPException(502,"Query unavailable") from None
        response.headers["Cache-Control"]="no-store"
        return result
    return router
