"""Atomic bounded feature override changes for trusted management services."""
from sqlalchemy import delete,tuple_
from .orm_tools import sync_call
from .pennant import Features
from .persistent_feature_assignments import FeatureAssignment, Assignments

def change_assignments(features, actor, changes, authorize):
    """Apply (feature, subject, enabled-or-None) changes in one transaction."""
    if not isinstance(features, Features) or not callable(authorize):
        raise TypeError("Feature catalog and explicit authorization required")
    if not isinstance(changes, (list, tuple)) or not 1 <= len(changes) <= 100:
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
    normalized.sort()
    if actor is None or any(sync_call(authorize,actor,f,subject,enabled) is not True
                            for f,subject,enabled in normalized):
        raise PermissionError("Assignment denied")
    removed=[(f,subject) for f,subject,enabled in normalized if enabled is None]
    replacements=[{"feature":f,"subject":subject,"enabled":enabled}
                  for f,subject,enabled in normalized if enabled is not None]
    table=FeatureAssignment.__table__
    with features.db.transaction() as s:
        if removed:
            s.execute(delete(table).where(tuple_(table.c.feature,table.c.subject).in_(removed)))
        if replacements:
            dialect=s.get_bind(mapper=FeatureAssignment).dialect.name
            if dialect in ("sqlite","postgresql"):
                if dialect=="sqlite":
                    from sqlalchemy.dialects.sqlite import insert
                else:
                    from sqlalchemy.dialects.postgresql import insert
                stmt=insert(table).values(replacements)
                s.execute(stmt.on_conflict_do_update(
                    index_elements=[table.c.feature,table.c.subject],
                    set_={"enabled":stmt.excluded.enabled}))
            else:
                for row in replacements:
                    s.merge(FeatureAssignment(**row))
        s.flush()
    return len(normalized)
