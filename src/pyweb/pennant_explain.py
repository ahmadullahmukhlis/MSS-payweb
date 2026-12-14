"""Explain feature decisions without exposing unrelated assignments."""
from .pennant import Features
from .persistent_feature_assignments import Assignments,FeatureAssignment

def explain_feature(features,actor,name,subject,principal,authorize):
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and authorization policy required")
    Assignments.validate(name,subject)
    if name not in features.definitions:raise ValueError("Unknown feature")
    if actor is None or authorize(actor,name,subject) is not True:
        raise PermissionError("Feature explanation denied")
    definition=features.definitions[name]
    if definition.eligible(principal) is not True:
        return {"feature":name,"active":False,"reason":"ineligible"}
    with features.db.transaction() as s:
        row=s.get(FeatureAssignment,(name,subject))
        if row is not None:
            return {"feature":name,"active":row.enabled,"reason":"override"}
    return {"feature":name,"active":features.rollout.bucket(name,subject)<definition.basis_points,
            "reason":"rollout"}
