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

from itertools import islice

class AssignmentConflict(RuntimeError):
    """An assignment no longer matches the expected state."""

def conditional_assignment_plan(features,changes):
    """Normalize a bounded batch of existing-assignment transitions."""
    if not isinstance(features,Features) or isinstance(changes,(str,bytes)):
        raise ValueError("Invalid assignment batch")
    rows=tuple(islice(changes,101))
    if not 1<=len(rows)<=100:
        raise ValueError("Invalid batch size")
    result=[]; seen=set()
    for row in rows:
        if not isinstance(row,(list,tuple)) or len(row)!=4:
            raise ValueError("Expected name, subject, expected and replacement")
        name,subject,expected,enabled=row
        Assignments.validate(name,subject)
        if name not in features.definitions or type(expected) is not bool or (enabled is not None and type(enabled) is not bool):
            raise ValueError("Invalid assignment transition")
        key=(name,subject)
        if key in seen:
            raise ValueError("Duplicate assignment")
        seen.add(key)
        result.append((name,subject,expected,enabled))
    return tuple(sorted(result,key=lambda row:row[:2]))

def authorize_assignment_plan(features,actor,changes,authorize):
    from .orm_tools import sync_call
    rows=conditional_assignment_plan(features,changes)
    if actor is None or not callable(authorize):
        raise PermissionError("Assignment denied")
    if any(sync_call(authorize,actor,name,subject,enabled) is not True for name,subject,expected,enabled in rows):
        raise PermissionError("Assignment denied")
    return rows

def compare_assignment_batch(features,actor,changes,authorize):
    """Commit all transitions or roll the entire batch back on conflict."""
    rows=authorize_assignment_plan(features,actor,changes,authorize)
    try:
        with features.db.transaction() as session:
            for name,subject,expected,enabled in rows:
                predicate=(FeatureAssignment.feature==name,FeatureAssignment.subject==subject,FeatureAssignment.enabled==expected)
                stmt=delete(FeatureAssignment).where(*predicate) if enabled is None else update(FeatureAssignment).where(*predicate).values(enabled=enabled)
                if session.execute(stmt).rowcount!=1:
                    raise AssignmentConflict("Assignment state changed")
        return True
    except AssignmentConflict:
        return False

def require_assignment_batch(features,actor,changes,authorize):
    if not compare_assignment_batch(features,actor,changes,authorize):
        raise AssignmentConflict("Assignment state changed")
    return True

def compare_subject_assignments(features,actor,subject,changes,authorize):
    if not isinstance(changes,dict) or not 1<=len(changes)<=100 or any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in changes.values()):
        raise ValueError("Invalid subject changes")
    return compare_assignment_batch(features,actor,[(name,subject,*values) for name,values in changes.items()],authorize)

def compare_feature_subjects(features,actor,name,changes,authorize):
    if not isinstance(changes,dict) or not 1<=len(changes)<=100 or any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in changes.values()):
        raise ValueError("Invalid feature changes")
    return compare_assignment_batch(features,actor,[(name,subject,*values) for subject,values in changes.items()],authorize)

def conditional_enable(features,actor,name,subjects,authorize):
    if not isinstance(subjects,(tuple,list)) or not 1<=len(subjects)<=100:
        raise ValueError("Invalid subjects")
    return compare_assignment_batch(features,actor,[(name,s,False,True) for s in subjects],authorize)

def conditional_disable(features,actor,name,subjects,authorize):
    if not isinstance(subjects,(tuple,list)) or not 1<=len(subjects)<=100:
        raise ValueError("Invalid subjects")
    return compare_assignment_batch(features,actor,[(name,s,True,False) for s in subjects],authorize)

def conditional_clear(features,actor,name,expected,authorize):
    if not isinstance(expected,dict) or not 1<=len(expected)<=100:
        raise ValueError("Invalid subjects")
    return compare_assignment_batch(features,actor,[(name,s,value,None) for s,value in expected.items()],authorize)

def assignment_batch_report(features,changes):
    rows=conditional_assignment_plan(features,changes)
    return {"count":len(rows),"enabled":sum(v is True for *_,v in rows),"disabled":sum(v is False for *_,v in rows),"removed":sum(v is None for *_,v in rows)}
