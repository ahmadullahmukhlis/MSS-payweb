"""Evaluate composite route requirements from one feature snapshot."""
from fastapi import Depends,HTTPException
from .pennant import Features
from .pennant_guard import FeatureContext
from .persistent_feature_assignments import Assignments

def require_features(features,names,resolve_context,*,mode="all"):
    if not isinstance(features,Features) or not callable(resolve_context):
        raise TypeError("Feature catalog and trusted resolver required")
    if mode not in ("all","any") or not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Invalid feature requirement")
    if any(not isinstance(n,str) or n not in features.definitions for n in names) or len(set(names))!=len(names):
        raise ValueError("Unknown or duplicate feature")
    names=tuple(names)
    def guard(context=Depends(resolve_context)):
        if not isinstance(context,FeatureContext) or context.principal is None:
            raise HTTPException(404,"Not found")
        try:Assignments.validate(names[0],context.subject)
        except ValueError:raise HTTPException(404,"Not found") from None
        result=features.snapshot(context.subject,context.principal,names=names)
        if not (all(result.values()) if mode=="all" else any(result.values())):
            raise HTTPException(404,"Not found")
        return context
    return guard
