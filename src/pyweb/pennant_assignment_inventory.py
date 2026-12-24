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
    if actor is None or sync_call(authorize,actor,name) is not True:
        raise PermissionError("Assignment inventory denied")
    stmt=select(FeatureAssignment.subject,FeatureAssignment.enabled).where(FeatureAssignment.feature==name)
    if after is not None:stmt=stmt.where(FeatureAssignment.subject>after)
    with features.db.transaction() as s:
        rows=s.execute(stmt.order_by(FeatureAssignment.subject).limit(limit+1)).all()
    return {"assignments":[{"subject":subject,"enabled":enabled} for subject,enabled in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

from sqlalchemy import func
from .orm_tools import sync_call

def assignment_scope(features,actor,name,authorize):
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and explicit policy required")
    if not isinstance(name,str) or name not in features.definitions:
        raise ValueError("Unknown feature")
    if actor is None or sync_call(authorize,actor,name) is not True:
        raise PermissionError("Assignment inventory denied")
    return FeatureAssignment.feature==name

def assignment_filtered_page(features,actor,name,authorize,*,enabled=None,after=None,limit=100):
    scope=assignment_scope(features,actor,name,authorize)
    if enabled is not None and type(enabled) is not bool or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid assignment page")
    stmt=select(FeatureAssignment.subject,FeatureAssignment.enabled).where(scope)
    if enabled is not None: stmt=stmt.where(FeatureAssignment.enabled==enabled)
    if after is not None:
        Assignments.validate(name,after)
        stmt=stmt.where(FeatureAssignment.subject>after)
    with features.db.transaction() as s:
        rows=s.execute(stmt.order_by(FeatureAssignment.subject).limit(limit+1)).all()
    return {"assignments":[{"subject":a,"enabled":b} for a,b in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def assignment_counts(features,actor,name,authorize):
    scope=assignment_scope(features,actor,name,authorize)
    with features.db.transaction() as s:
        rows=dict(s.execute(select(FeatureAssignment.enabled,func.count()).where(scope).group_by(FeatureAssignment.enabled)).all())
    return {"enabled":rows.get(True,0),"disabled":rows.get(False,0)}

def assignment_count_batch(features,actor,names,authorize):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid feature selection")
    for name in names: assignment_scope(features,actor,name,authorize)
    with features.db.transaction() as s:
        rows=s.execute(select(FeatureAssignment.feature,FeatureAssignment.enabled,func.count()).where(FeatureAssignment.feature.in_(names)).group_by(FeatureAssignment.feature,FeatureAssignment.enabled)).all()
    result={name:{"enabled":0,"disabled":0} for name in names}
    for name,enabled,count in rows:
        result[name]["enabled" if enabled else "disabled"]=count
    return result

def assignment_subject_lookup(features,actor,name,subject,authorize):
    scope=assignment_scope(features,actor,name,authorize)
    Assignments.validate(name,subject)
    with features.db.transaction() as s:
        row=s.execute(select(FeatureAssignment.enabled).where(scope,FeatureAssignment.subject==subject)).one_or_none()
    return None if row is None else row[0]

def assignment_subject_selection(features,actor,name,subjects,authorize):
    scope=assignment_scope(features,actor,name,authorize)
    if not isinstance(subjects,(list,tuple)) or not 1<=len(subjects)<=100:
        raise ValueError("Invalid subject selection")
    for subject in subjects: Assignments.validate(name,subject)
    if len(set(subjects))!=len(subjects): raise ValueError("Duplicate subjects")
    with features.db.transaction() as s:
        rows=dict(s.execute(select(FeatureAssignment.subject,FeatureAssignment.enabled).where(scope,FeatureAssignment.subject.in_(subjects))).all())
    return {subject:rows.get(subject) for subject in subjects}

def assignment_filtered_pages(features,actor,name,authorize,*,enabled=None,after=None,limit=100,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:
        raise ValueError("Invalid page budget")
    for _ in range(max_pages):
        page=assignment_filtered_page(features,actor,name,authorize,enabled=enabled,after=after,limit=limit)
        yield page
        cursor=page["next_after"]
        if cursor is None: return
        if after is not None and cursor<=after: raise RuntimeError("Assignment cursor did not advance")
        after=cursor

def assignment_collect_filtered(features,actor,name,authorize,*,maximum=10000,**options):
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid inventory budget")
    rows=[];cursor=None
    for page in assignment_filtered_pages(features,actor,name,authorize,**options):
        rows.extend(page["assignments"]);cursor=page["next_after"]
        if len(rows)>maximum: raise ValueError("Assignment inventory exceeds budget")
    return {"assignments":rows,"next_after":cursor,"complete":cursor is None}

def assignment_override_ratio(features,actor,name,authorize):
    counts=assignment_counts(features,actor,name,authorize)
    total=sum(counts.values())
    return counts["enabled"]/total if total else None

def assignment_inventory_gate(features,actor,name,authorize,*,maximum_enabled,maximum_disabled):
    if any(type(v) is not int or v<0 for v in (maximum_enabled,maximum_disabled)):
        raise ValueError("Invalid assignment budget")
    counts=assignment_counts(features,actor,name,authorize)
    return {**counts,"ready":counts["enabled"]<=maximum_enabled and counts["disabled"]<=maximum_disabled}
