"""Explain a target feature using an application-owned principal resolver."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .pennant import Features
from .pennant_explain import explain_feature

def explanation_router(features,current_user,resolve_subject,authorize):
    if not isinstance(features,Features) or not all(callable(f) for f in (current_user,resolve_subject,authorize)):
        raise TypeError("Trusted feature catalog and resolvers required")
    router=APIRouter(prefix="/features/explanations")
    headers={"Cache-Control":"private, no-store"}
    @router.get("/{feature}")
    def explain(feature:str,response:Response,subject:str=Query(min_length=1,max_length=160),user=Depends(current_user)):
        response.headers.update(headers)
        if user is None or authorize(user,feature,subject) is not True:
            raise HTTPException(403,"Access denied",headers=headers)
        if feature not in features.definitions:raise HTTPException(404,"Unknown feature",headers=headers)
        principal=resolve_subject(user,subject)
        if principal is None:raise HTTPException(404,"Unknown subject",headers=headers)
        try:return explain_feature(features,user,feature,subject,principal,authorize)
        except PermissionError:raise HTTPException(403,"Access denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid feature",headers=headers) from None
    return router
