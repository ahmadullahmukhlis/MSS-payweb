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

def normalize_providers(providers,*,limit=100):
    from itertools import islice
    if isinstance(providers,(str,bytes)) or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid provider selection")
    rows=tuple(islice(providers,limit+1))
    if len(rows)>limit:raise ValueError("Too many providers")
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
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"retained":tuple(sorted(a&b)),"linked":tuple(sorted(b-a)),"unlinked":tuple(sorted(a-b))}

def provider_report(linked,*,required=(),allowed=None):
    linked=normalize_providers(linked)
    return {"providers":linked,"count":len(linked),"missing":missing_providers(linked,required),"unexpected":() if allowed is None else unexpected_providers(linked,allowed)}

def require_provider_policy(linked,**policy):
    report=provider_report(linked,**policy)
    if report["missing"] or report["unexpected"]:raise PermissionError("Provider policy not satisfied")
    return report

def authorized_provider_report(auth,user_id,configured=None,*,actor,authorize,**policy):
    linked=authorized_providers(auth,user_id,actor=actor,authorize=authorize)
    if configured is not None:
        if policy:raise ValueError("Choose readiness or provider policy")
        return provider_readiness(linked,configured)
    return provider_report(linked,**policy)

def validate_identity_owner(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid owner")
    return uid

def linked_providers(auth,uid):
    validate_identity_owner(uid)
    with auth.db.transaction() as s:
        return normalize_providers(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==uid).distinct().order_by(SocialIdentity.provider).limit(101)))

def provider_comparison(linked,configured):
    a,b=map(lambda rows:set(normalize_providers(rows)),(linked,configured))
    return {"linked_enabled":tuple(sorted(a&b)),"linked_unconfigured":tuple(sorted(a-b)),"available_unlinked":tuple(sorted(b-a))}

def provider_readiness(linked,configured):
    report=provider_comparison(linked,configured)
    return {**report,"linked_count":len(report["linked_enabled"])+len(report["linked_unconfigured"]),"has_configured_link":bool(report["linked_enabled"])}

def provider_readiness_router(auth,configured):
    configured=normalize_providers(configured)
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identity-readiness")
    def readiness(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Authorization"
        return provider_readiness(linked_providers(auth,user["id"]),configured)
    return router
