"""Clear selected overrides without changing other subjects or feature definitions."""
from sqlalchemy import delete
from .pennant import Features
from .persistent_feature_assignments import Assignments,FeatureAssignment

def reset_subject(features,actor,subject,names,authorize):
    if not isinstance(features,Features) or not callable(authorize):raise TypeError("Feature catalog and policy required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:raise ValueError("Invalid feature selection")
    for name in names:
        if not isinstance(name,str):raise ValueError("Invalid feature name")
        Assignments.validate(name,subject)
        if name not in features.definitions:raise ValueError("Unknown feature")
    if len(set(names))!=len(names):raise ValueError("Duplicate feature")
    if actor is None or any(authorize(actor,name,subject,None) is not True for name in names):
        raise PermissionError("Reset denied")
    with features.db.transaction() as s:
        removed=s.execute(delete(FeatureAssignment).where(FeatureAssignment.subject==subject,FeatureAssignment.feature.in_(names))).rowcount
    return {"removed":removed}

from sqlalchemy import select
from .orm_tools import sync_call

def reset_name_selection(features,subject,names):
    if not isinstance(features,Features) or not isinstance(names,(tuple,list)) or not 1<=len(names)<=100: raise ValueError("Invalid feature selection")
    for name in names:
        Assignments.validate(name,subject)
        if name not in features.definitions: raise ValueError("Unknown feature")
    if len(set(names))!=len(names): raise ValueError("Duplicate feature")
    return tuple(sorted(names))

def reset_authorized_names(features,actor,subject,names,authorize):
    names=reset_name_selection(features,subject,names)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n,subject,None) is not True for n in names): raise PermissionError("Reset denied")
    return names

def reset_preview(features,actor,subject,names,authorize):
    names=reset_authorized_names(features,actor,subject,names,authorize)
    with features.db.transaction() as s:
        actual=dict(s.execute(select(FeatureAssignment.feature,FeatureAssignment.enabled).where(FeatureAssignment.subject==subject,FeatureAssignment.feature.in_(names))).all())
    return {name:actual.get(name) for name in names}

def reset_validate_expected(features,subject,expected):
    if not isinstance(expected,dict) or any(v is not None and type(v) is not bool for v in expected.values()): raise ValueError("Invalid expected states")
    names=reset_name_selection(features,subject,list(expected))
    return {name:expected[name] for name in names}

def reset_conditional(features,actor,subject,expected,authorize):
    expected=reset_validate_expected(features,subject,expected)
    names=reset_authorized_names(features,actor,subject,list(expected),authorize)
    # Only reset overrides that were present when reviewed. An absent override
    # is never deleted, even if inserted concurrently.
    with features.db.transaction() as s:
        rows=dict(s.execute(select(FeatureAssignment.feature,FeatureAssignment.enabled).where(FeatureAssignment.subject==subject,FeatureAssignment.feature.in_(names)).order_by(FeatureAssignment.feature).with_for_update()).all())
        if any(rows.get(name) is not expected[name] for name in names): raise RuntimeError("Assignment changed")
        removed=0
        for name,value in expected.items():
            if value is None: continue
            count=s.execute(delete(FeatureAssignment).where(FeatureAssignment.subject==subject,FeatureAssignment.feature==name,FeatureAssignment.enabled==value)).rowcount
            if count!=1: raise RuntimeError("Assignment changed")
            removed+=count
    return {"removed":removed}

def reset_preview_summary(expected):
    if not isinstance(expected,dict) or any(not isinstance(k,str) or (v is not None and type(v) is not bool) for k,v in expected.items()): raise ValueError("Invalid preview")
    return {"present":sum(v is not None for v in expected.values()),"enabled":sum(v is True for v in expected.values()),"disabled":sum(v is False for v in expected.values()),"absent":sum(v is None for v in expected.values())}

def reset_enabled_only(features,actor,subject,names,authorize):
    rows=reset_preview(features,actor,subject,names,authorize)
    expected={k:v for k,v in rows.items() if v is True}
    return reset_conditional(features,actor,subject,expected,authorize) if expected else {"removed":0}

def reset_disabled_only(features,actor,subject,names,authorize):
    rows=reset_preview(features,actor,subject,names,authorize)
    expected={k:v for k,v in rows.items() if v is False}
    return reset_conditional(features,actor,subject,expected,authorize) if expected else {"removed":0}

def reset_review_digest(features,subject,expected):
    import hashlib,json
    rows=reset_validate_expected(features,subject,expected)
    return hashlib.sha256(json.dumps({"subject":subject,"expected":rows},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def reset_reviewed_subject(features,actor,subject,expected,authorize,*,digest):
    import hmac
    if not isinstance(digest,str) or not digest.isascii() or not hmac.compare_digest(reset_review_digest(features,subject,expected),digest): raise ValueError("Reset plan changed")
    return reset_conditional(features,actor,subject,expected,authorize)
