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
