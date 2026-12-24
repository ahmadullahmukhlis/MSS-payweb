"""Compare-and-set a persisted feature override without a read/write race."""
from sqlalchemy import update,delete,tuple_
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
    if isinstance(changes,(list,tuple)) and changes and isinstance(changes[0],dict):
        changes=tuple((c['name'],c['subject'],c['expected'],c['enabled']) for c in conditional_plan(features,changes))
    rows=authorize_assignment_plan(features,actor,changes,authorize)
    try:
        with features.db.transaction() as session:
            groups={}
            for name,subject,expected,enabled in rows:
                groups.setdefault(enabled,[]).append((name,subject,expected))
            for enabled,keys in groups.items():
                predicate=tuple_(FeatureAssignment.feature,FeatureAssignment.subject,
                                 FeatureAssignment.enabled).in_(keys)
                stmt=delete(FeatureAssignment).where(predicate) if enabled is None else update(
                    FeatureAssignment).where(predicate).values(enabled=enabled)
                if session.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(keys):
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

def compare_confirmed_batch(features,actor,changes,*,authorize,expected_digest):
    import hmac
    rows=conditional_plan(features,changes)
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(conditional_plan_digest(features,rows),expected_digest):raise ValueError('Change plan mismatch')
    return compare_assignment_batch(features,actor,rows,authorize=authorize)


def assignment_state_plan(features,changes):
    """None denotes an absent override, not a disabled feature."""
    if not isinstance(features,Features) or not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=100:
        raise ValueError("Invalid assignment state plan")
    rows=[]
    seen=set()
    for row in changes:
        if not isinstance(row,(tuple,list)) or len(row)!=4:
            raise ValueError("Invalid state transition")
        feature,subject,expected,replacement=row
        Assignments.validate(feature,subject)
        if (feature not in features.definitions
                or expected is not None and type(expected) is not bool
                or replacement is not None and type(replacement) is not bool
                or expected is None and replacement is None):
            raise ValueError("Invalid state transition")
        key=(feature,subject)
        if key in seen:raise ValueError("Duplicate assignment")
        seen.add(key)
        rows.append((feature,subject,expected,replacement))
    return tuple(sorted(rows,key=lambda r:r[:2]))


def assignment_state_digest(features,changes):
    import hashlib,json
    rows=assignment_state_plan(features,changes)
    return hashlib.sha256(json.dumps(rows,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()


def _authorize_state_plan(features,actor,changes,authorize):
    from .orm_tools import sync_call
    rows=assignment_state_plan(features,changes)
    if actor is None or not callable(authorize) or any(
            sync_call(authorize,actor,name,subject,replacement) is not True
            for name,subject,_,replacement in rows):
        raise PermissionError("Assignment denied")
    return rows


def preview_assignment_states(features,actor,changes,authorize):
    """Read a reviewed plan without modifying stored overrides."""
    from sqlalchemy import select
    rows=_authorize_state_plan(features,actor,changes,authorize)
    keys=[r[:2] for r in rows]
    with features.db.transaction() as session:
        stored={(name,subject):enabled for name,subject,enabled in session.execute(
            select(FeatureAssignment.feature,FeatureAssignment.subject,FeatureAssignment.enabled)
            .where(tuple_(FeatureAssignment.feature,FeatureAssignment.subject).in_(keys)))}
    result=tuple({"feature":name,"subject":subject,"current":stored.get((name,subject)),
                  "expected":expected,"replacement":replacement,
                  "matches":stored.get((name,subject)) is expected}
                 for name,subject,expected,replacement in rows)
    return {"changes":result,"ready":all(r["matches"] for r in result),
            "digest":assignment_state_digest(features,rows)}


def compare_assignment_states(features,actor,changes,*,authorize,confirmed=False,expected_digest=None):
    """Atomic absent/present transitions on SQLite and PostgreSQL.

    A digest binds the reviewed plan, not the actor's authority. Conflicts
    roll back the entire transaction. Database errors propagate separately.
    """
    import hmac
    rows=_authorize_state_plan(features,actor,changes,authorize)
    if confirmed is not True:raise PermissionError("Assignment confirmation required")
    if expected_digest is not None and (not isinstance(expected_digest,str)
            or not expected_digest.isascii()
            or not hmac.compare_digest(assignment_state_digest(features,rows),expected_digest)):
        raise ValueError("Assignment plan mismatch")
    table=FeatureAssignment.__table__
    try:
        with features.db.transaction() as session:
            dialect=session.get_bind(mapper=FeatureAssignment).dialect.name
            if dialect=="sqlite":
                from sqlalchemy.dialects.sqlite import insert
            elif dialect=="postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:
                raise NotImplementedError("Conditional insertion requires SQLite or PostgreSQL")
            for name,subject,expected,replacement in rows:
                if expected is None:
                    stmt=insert(table).values(feature=name,subject=subject,enabled=replacement)
                    stmt=stmt.on_conflict_do_nothing(index_elements=[table.c.feature,table.c.subject])
                else:
                    predicate=(table.c.feature==name,table.c.subject==subject,table.c.enabled==expected)
                    stmt=(delete(table).where(*predicate) if replacement is None
                          else update(table).where(*predicate).values(enabled=replacement))
                result=session.execute(stmt)
                if result.rowcount!=1:raise AssignmentConflict("Assignment state changed")
        return True
    except AssignmentConflict:
        return False
