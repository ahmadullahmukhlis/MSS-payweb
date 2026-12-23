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

def validate_client_flags(flags):
    if not isinstance(flags,dict) or len(flags)>100 or any(not isinstance(k,str) or not k or len(k)>120 or type(v) is not bool for k,v in flags.items()):raise ValueError('Invalid client flag snapshot')
    return dict(flags)

def enabled_client_flags(flags):
    return tuple(sorted(k for k,v in validate_client_flags(flags).items() if v))

def disabled_client_flags(flags):
    return tuple(sorted(k for k,v in validate_client_flags(flags).items() if not v))

def select_client_flags(flags,names):
    rows=validate_client_flags(flags)
    if not isinstance(names,(tuple,list)) or len(set(names))!=len(names) or not set(names)<=rows.keys():raise ValueError('Unknown flag selection')
    return {k:rows[k] for k in names}

def client_flag_changes(before,after):
    a,b=validate_client_flags(before),validate_client_flags(after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'enabled':tuple(sorted(k for k in a.keys()&b.keys() if not a[k] and b[k])),'disabled':tuple(sorted(k for k in a.keys()&b.keys() if a[k] and not b[k]))}

def client_flag_digest(flags):
    import hashlib,json
    return hashlib.sha256(json.dumps(validate_client_flags(flags),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def client_flag_report(flags):
    rows=validate_client_flags(flags)
    return {'count':len(rows),'enabled':enabled_client_flags(rows),'disabled':disabled_client_flags(rows),'digest':client_flag_digest(rows)}

def require_client_flag_contract(flags,expected):
    rows=validate_client_flags(flags);expected=validate_client_flags(expected)
    if any(k not in rows or rows[k] is not v for k,v in expected.items()):raise ValueError('Flag contract mismatch')
    return rows

def client_flag_document(flags):
    return {'features':validate_client_flags(flags),'digest':client_flag_digest(flags)}

def verify_client_flag_document(document):
    import hmac
    if not isinstance(document,dict) or set(document)!={'features','digest'} or not isinstance(document['digest'],str) or not document['digest'].isascii() or not hmac.compare_digest(client_flag_digest(document['features']),document['digest']):raise ValueError('Snapshot digest mismatch')
    return validate_client_flags(document['features'])
