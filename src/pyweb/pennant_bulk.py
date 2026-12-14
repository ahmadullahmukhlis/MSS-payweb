"""Atomic bounded feature override changes for trusted management services."""
from sqlalchemy import delete
from .pennant import Features
from .persistent_feature_assignments import FeatureAssignment, Assignments

def change_assignments(features, actor, changes, authorize):
    """Apply (feature, subject, enabled-or-None) changes in one transaction."""
    if not isinstance(features, Features) or not callable(authorize):
        raise TypeError("Feature catalog and explicit authorization required")
    if actor is None or not isinstance(changes, (list, tuple)) or not 1 <= len(changes) <= 100:
        raise ValueError("Invalid assignment batch")
    normalized = []
    seen = set()
    for item in changes:
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ValueError("Invalid assignment")
        feature, subject, enabled = item
        Assignments.validate(feature, subject)
        if feature not in features.definitions or (enabled is not None and type(enabled) is not bool):
            raise ValueError("Invalid feature or value")
        key = (feature, subject)
        if key in seen:
            raise ValueError("Duplicate assignment")
        seen.add(key)
        normalized.append((feature, subject, enabled))
    with features.db.transaction() as s:
        for feature, subject, enabled in sorted(normalized):
            if authorize(actor, feature, subject, enabled) is not True:
                raise PermissionError("Assignment denied")
            if enabled is None:
                s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature == feature, FeatureAssignment.subject == subject))
            else:
                s.merge(FeatureAssignment(feature=feature, subject=subject, enabled=enabled))
        s.flush()
    return len(normalized)
