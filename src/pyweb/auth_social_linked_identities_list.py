from sqlalchemy import select
from fastapi import APIRouter,Depends,Response
from .social import SocialIdentity

def identities_router(auth):
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identities")
    def identities(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            rows=s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).order_by(SocialIdentity.provider)).all()
        response.headers["Cache-Control"]="no-store"
        return {"providers":list(rows)}
    return router

def validate_identity_owner(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid owner")
    return uid

def validate_provider(name):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}",name):raise ValueError("Invalid provider")
    return name

def normalize_providers(providers,*,limit=100):
    from itertools import islice
    if isinstance(providers,str) or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid provider selection")
    rows=tuple(islice(providers,limit+1))
    if len(rows)>limit:raise ValueError("Provider limit exceeded")
    return tuple(sorted(set(validate_provider(n) for n in rows)))

def linked_providers(auth,uid):
    validate_identity_owner(uid)
    with auth.db.transaction() as s:
        return normalize_providers(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==uid).order_by(SocialIdentity.provider).limit(101)))

def provider_comparison(linked,configured):
    a,b=map(lambda rows:set(normalize_providers(rows)),(linked,configured))
    return {"linked_enabled":tuple(sorted(a&b)),"linked_unconfigured":tuple(sorted(a-b)),"available_unlinked":tuple(sorted(b-a))}

def provider_readiness(linked,configured):
    report=provider_comparison(linked,configured)
    return {**report,"linked_count":len(report["linked_enabled"])+len(report["linked_unconfigured"]),"has_configured_link":bool(report["linked_enabled"])}

def provider_changes(previous,current):
    a,b=map(lambda rows:set(normalize_providers(rows)),(previous,current))
    return {"linked":tuple(sorted(b-a)),"unlinked":tuple(sorted(a-b))}

def authorized_providers(auth,uid,*,actor,authorize):
    validate_identity_owner(uid)
    if actor is None or not callable(authorize) or authorize(actor,uid) is not True:raise PermissionError("Identity inventory denied")
    return linked_providers(auth,uid)

def authorized_provider_report(auth,uid,configured,*,actor,authorize):
    return provider_readiness(authorized_providers(auth,uid,actor=actor,authorize=authorize),configured)

def provider_readiness_router(auth,configured):
    configured=normalize_providers(configured)
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identity-readiness")
    def readiness(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return provider_readiness(linked_providers(auth,user["id"]),configured)
    return router
