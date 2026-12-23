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

def conditional_change(features,name,subject,*,expected,enabled):
    if not isinstance(features,Features):raise TypeError('Expected feature catalog')
    Assignments.validate(name,subject)
    if name not in features.definitions or type(expected) is not bool or enabled is not None and type(enabled) is not bool:raise ValueError('Invalid conditional assignment')
    return dict(name=name,subject=subject,expected=expected,enabled=enabled)

def conditional_plan(features,changes):
    if not isinstance(changes,(list,tuple)) or not 1<=len(changes)<=100 or any(not isinstance(c,dict) or set(c)!={'name','subject','expected','enabled'} for c in changes):raise ValueError('Invalid conditional plan')
    rows=tuple(conditional_change(features,**c) for c in changes)
    if len({(c['name'],c['subject']) for c in rows})!=len(rows):raise ValueError('Duplicate assignment')
    return tuple(sorted(rows,key=lambda c:(c['name'],c['subject'])))

def conditional_plan_summary(features,changes):
    rows=conditional_plan(features,changes)
    return {'count':len(rows),'updates':sum(c['enabled'] is not None for c in rows),'deletions':sum(c['enabled'] is None for c in rows)}

def conditional_plan_digest(features,changes):
    import hashlib,json
    return hashlib.sha256(json.dumps(conditional_plan(features,changes),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def authorize_conditional_plan(features,actor,changes,authorize):
    from .orm_tools import sync_call
    rows=conditional_plan(features,changes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,c['name'],c['subject'],c['enabled']) is not True for c in rows):raise PermissionError('Assignment denied')
    return rows

def conditional_statement(features,change):
    c=conditional_change(features,**change)
    predicate=(FeatureAssignment.feature==c['name'],FeatureAssignment.subject==c['subject'],FeatureAssignment.enabled==c['expected'])
    return delete(FeatureAssignment).where(*predicate) if c['enabled'] is None else update(FeatureAssignment).where(*predicate).values(enabled=c['enabled'])

def conditional_plan_statements(features,actor,changes,authorize):
    return tuple(conditional_statement(features,c) for c in authorize_conditional_plan(features,actor,changes,authorize))

def compare_assignment_batch(features,actor,changes,*,authorize):
    statements=conditional_plan_statements(features,actor,changes,authorize)
    class Conflict(Exception):pass
    try:
        with features.db.transaction() as session:
            for stmt in statements:
                if session.execute(stmt).rowcount!=1:raise Conflict()
    except Conflict:return False
    return True

def compare_confirmed_batch(features,actor,changes,*,authorize,expected_digest):
    import hmac
    rows=conditional_plan(features,changes)
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(conditional_plan_digest(features,rows),expected_digest):raise ValueError('Change plan mismatch')
    return compare_assignment_batch(features,actor,rows,authorize=authorize)

def require_assignment_batch(features,actor,changes,*,authorize):
    if not compare_assignment_batch(features,actor,changes,authorize=authorize):raise RuntimeError('Assignment conflict')
    return True
