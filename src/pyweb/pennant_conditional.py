"""Compare-and-set a persisted feature override without a read/write race."""
from sqlalchemy import update,delete
from .pennant import Features
from .persistent_feature_assignments import FeatureAssignment,Assignments

def compare_assignment(features,actor,name,subject,*,expected,enabled,authorize):
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and explicit policy required")
    Assignments.validate(name,subject)
    if name not in features.definitions or type(expected) is not bool or (enabled is not None and type(enabled) is not bool):
        raise ValueError("Invalid conditional assignment")
    from .orm_tools import sync_call
    if actor is None or sync_call(authorize,actor,name,subject,enabled) is not True:
        raise PermissionError("Assignment denied")
    predicate=(FeatureAssignment.feature==name,FeatureAssignment.subject==subject,FeatureAssignment.enabled==expected)
    with features.db.transaction() as session:
        if enabled is None:
            changed=session.execute(delete(FeatureAssignment).where(*predicate)).rowcount
        else:
            changed=session.execute(update(FeatureAssignment).where(*predicate).values(enabled=enabled)).rowcount
        return changed==1
