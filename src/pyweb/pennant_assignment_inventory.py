"""Read explicitly persisted overrides for a permitted feature."""
from sqlalchemy import select
from .pennant import Features
from .persistent_feature_assignments import Assignments,FeatureAssignment

def assignment_page(features,actor,name,authorize,*,after=None,limit=100):
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and explicit policy required")
    if not isinstance(name,str) or name not in features.definitions:
        raise ValueError("Unknown feature")
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid limit")
    if after is not None:Assignments.validate(name,after)
    if actor is None or authorize(actor,name) is not True:
        raise PermissionError("Assignment inventory denied")
    stmt=select(FeatureAssignment.subject,FeatureAssignment.enabled).where(FeatureAssignment.feature==name)
    if after is not None:stmt=stmt.where(FeatureAssignment.subject>after)
    with features.db.transaction() as s:
        rows=s.execute(stmt.order_by(FeatureAssignment.subject).limit(limit+1)).all()
    return {"assignments":[{"subject":subject,"enabled":enabled} for subject,enabled in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}
