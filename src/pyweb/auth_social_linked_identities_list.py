from sqlalchemy import select
from fastapi import APIRouter,Depends,Response
from .social import SocialIdentity

def identities_router(auth,*,include_count=False):
    if type(include_count) is not bool:raise ValueError("Invalid identity inventory policy")
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identities")
    def identities(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            providers=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).distinct().order_by(SocialIdentity.provider)))
        result={"providers":providers}
        if include_count:result["count"]=len(providers)
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Authorization"
        return result
    return router

def validate_provider(provider):
    import re
    if not isinstance(provider,str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}",provider):raise ValueError("Invalid provider")
    return provider

def normalize_providers(providers):
    from itertools import islice
    rows=tuple(islice(providers,101))
    if len(rows)>100:raise ValueError("Too many providers")
    return tuple(sorted(set(validate_provider(p) for p in rows)))

def authorized_providers(auth,user_id,*,actor,authorize):
    if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user")
    if actor is None or not callable(authorize) or authorize(actor,user_id) is not True:raise PermissionError("Identity inventory denied")
    with auth.db.transaction() as s:
        return normalize_providers(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user_id).order_by(SocialIdentity.provider).limit(101)))

def missing_providers(linked,required):
    return tuple(sorted(set(normalize_providers(required))-set(normalize_providers(linked))))

def unexpected_providers(linked,allowed):
    return missing_providers(allowed,linked)

def is_linked(linked,provider):
    return validate_provider(provider) in normalize_providers(linked)

def provider_changes(previous,current):
    a=set(normalize_providers(previous));b=set(normalize_providers(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"retained":tuple(sorted(a&b))}

def provider_report(linked,*,required=(),allowed=None):
    linked=normalize_providers(linked)
    return {"providers":linked,"count":len(linked),"missing":missing_providers(linked,required),"unexpected":() if allowed is None else unexpected_providers(linked,allowed)}

def require_provider_policy(linked,**policy):
    report=provider_report(linked,**policy)
    if report["missing"] or report["unexpected"]:raise PermissionError("Provider policy not satisfied")
    return report

def authorized_provider_report(auth,user_id,*,actor,authorize,**policy):
    return provider_report(authorized_providers(auth,user_id,actor=actor,authorize=authorize),**policy)
