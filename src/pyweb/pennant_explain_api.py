"""Explain a target feature using an application-owned principal resolver."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .pennant import Features
from .pennant_explain import explain_feature,explain_subject_matrix
from .persistent_feature_assignments import Assignments
from .orm_tools import sync_call
from pydantic import BaseModel,ConfigDict,Field

class MatrixInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    names:list[str]=Field(min_length=1,max_length=100)
    subjects:list[str]=Field(min_length=1,max_length=100)

def explanation_router(features,current_user,resolve_subject,authorize):
    if not isinstance(features,Features) or not all(callable(f) for f in (current_user,resolve_subject,authorize)):
        raise TypeError("Trusted feature catalog and resolvers required")
    router=APIRouter(prefix="/features/explanations")
    headers={"Cache-Control":"private, no-store"}
    @router.post("/matrix")
    def matrix(data:MatrixInput,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        if user is None:raise HTTPException(403,"Access denied",headers=headers)
        names,subjects=tuple(data.names),tuple(data.subjects)
        if (len(set(names))!=len(names) or len(set(subjects))!=len(subjects)
                or len(names)*len(subjects)>5000):
            raise HTTPException(422,"Invalid selection",headers=headers)
        try:
            for name in names:
                for subject in subjects:Assignments.validate(name,subject)
        except ValueError:raise HTTPException(422,"Invalid selection",headers=headers) from None
        # Authorize the entire selection before resolving any principal.
        if any(sync_call(authorize,user,name,subject) is not True for subject in subjects for name in names):
            raise HTTPException(403,"Access denied",headers=headers)
        if any(name not in features.definitions for name in names):
            raise HTTPException(404,"Unknown feature",headers=headers)
        rows=[]
        for subject in subjects:
            principal=sync_call(resolve_subject,user,subject)
            if principal is None:raise HTTPException(404,"Unknown subject",headers=headers)
            rows.append((subject,principal))
        permitted={(name,subject) for subject in subjects for name in names}
        return explain_subject_matrix(features,user,names,rows,
            lambda actor,name,subject:actor is user and (name,subject) in permitted)

    @router.get("/{feature}")
    def explain(feature:str,response:Response,subject:str=Query(min_length=1,max_length=160),user=Depends(current_user)):
        response.headers.update(headers)
        if user is None or sync_call(authorize,user,feature,subject) is not True:
            raise HTTPException(403,"Access denied",headers=headers)
        if feature not in features.definitions:raise HTTPException(404,"Unknown feature",headers=headers)
        principal=sync_call(resolve_subject,user,subject)
        if principal is None:raise HTTPException(404,"Unknown subject",headers=headers)
        try:return explain_feature(features,user,feature,subject,principal,authorize)
        except PermissionError:raise HTTPException(403,"Access denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid feature",headers=headers) from None
    return router
