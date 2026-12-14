"""Read-only client feature flags; identity comes from trusted server authentication."""
from fastapi import APIRouter, Depends, HTTPException, Response
from .pennant import Features
from .pennant_guard import FeatureContext
from .persistent_feature_assignments import Assignments

def snapshot_router(features, resolve_context, *, exposed):
    if not isinstance(features, Features) or not callable(resolve_context):
        raise TypeError("Feature catalog and trusted resolver required")
    if not isinstance(exposed, (tuple, list)) or not 1 <= len(exposed) <= 100:
        raise ValueError("Explicit public feature allowlist required")
    names = tuple(exposed)
    if any(not isinstance(n, str) or n not in features.definitions for n in names) or len(set(names)) != len(names):
        raise ValueError("Invalid feature allowlist")
    router = APIRouter(prefix="/features")
    @router.get("")
    def snapshot(response: Response, context=Depends(resolve_context)):
        response.headers["Cache-Control"] = "private, no-store"
        if not isinstance(context, FeatureContext) or context.principal is None:
            raise HTTPException(401, "Authentication required", headers={"Cache-Control": "no-store"})
        try:
            Assignments.validate(names[0], context.subject)
        except ValueError:
            raise HTTPException(401, "Authentication required", headers={"Cache-Control": "no-store"}) from None
        return {"features": features.snapshot(context.subject, context.principal, names=names)}
    return router
