from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field,ConfigDict
class AgentInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    question:str=Field(min_length=1,max_length=2000)
def agent_router(auth,registry,admit):
    router=APIRouter(prefix="/ai")
    @router.post("/agent")
    def run(data:AgentInput,response:Response,user=Depends(auth.current_user)):
        if admit(user) is not True:raise HTTPException(429,"Agent admission denied")
        try:answer=registry.run(user,data.question)
        except PermissionError:raise HTTPException(403,"Agent operation denied") from None
        except (ValueError,RuntimeError):raise HTTPException(502,"Agent response unavailable") from None
        response.headers["Cache-Control"]="no-store"
        return {"answer":answer}
    return router
