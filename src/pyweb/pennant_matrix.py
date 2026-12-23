"""Evaluate a bounded feature-by-subject matrix with explicit target policies."""
from .pennant import Features
from .persistent_feature_assignments import Assignments,FeatureAssignment
from .orm_tools import sync_call
from sqlalchemy import select

def feature_matrix(features,actor,subjects,names,*,resolve_subject,authorize,include_reasons=False):
    if not isinstance(features,Features) or not callable(resolve_subject) or not callable(authorize):
        raise TypeError("Feature catalog and trusted resolvers required")
    if type(include_reasons) is not bool or not isinstance(subjects,(list,tuple)) or not 1<=len(subjects)<=50 or not isinstance(names,(list,tuple)) or not 1<=len(names)<=20:
        raise ValueError("Invalid matrix dimensions")
    for name in names:
        for subject in subjects:Assignments.validate(name,subject)
        if name not in features.definitions:raise ValueError("Unknown feature")
    if len(set(subjects))!=len(subjects) or len(set(names))!=len(names):raise ValueError("Duplicate matrix key")
    if actor is None or any(sync_call(authorize,actor,n,s) is not True for s in subjects for n in names):raise PermissionError("Matrix denied")
    principals={}
    for subject in subjects:
        principal=sync_call(resolve_subject,actor,subject)
        if principal is None:raise PermissionError("Subject unavailable")
        principals[subject]=principal
    with features.db.transaction() as s:
        overrides={(f,sub):enabled for f,sub,enabled in s.execute(select(
            FeatureAssignment.feature,FeatureAssignment.subject,FeatureAssignment.enabled).where(
            FeatureAssignment.feature.in_(names),FeatureAssignment.subject.in_(subjects)))}
    result={}
    for subject in subjects:
        values={}
        for name in names:
            definition=features.definitions[name]
            if sync_call(definition.eligible,principals[subject]) is not True:enabled,reason=False,"ineligible"
            elif (name,subject) in overrides:enabled,reason=overrides[(name,subject)],"assignment"
            else:enabled,reason=features.rollout.bucket(name,subject)<definition.basis_points,"rollout"
            values[name]={"enabled":enabled,"reason":reason} if include_reasons else enabled
        result[subject]=values
    return result


def matrix_summary(matrix):
    if not isinstance(matrix,dict) or not 1<=len(matrix)<=50:raise ValueError("Invalid feature matrix")
    totals={}
    expected=None
    for subject,values in matrix.items():
        if not isinstance(subject,str) or not isinstance(values,dict) or not 1<=len(values)<=20:raise ValueError("Invalid matrix row")
        if expected is None:expected=set(values)
        elif set(values)!=expected:raise ValueError("Inconsistent matrix fields")
        for name,value in values.items():
            if not isinstance(name,str):raise ValueError("Invalid feature name")
            enabled=value.get("enabled") if isinstance(value,dict) else value
            if type(enabled) is not bool:raise ValueError("Invalid feature decision")
            counts=totals.setdefault(name,{"enabled":0,"disabled":0})
            counts["enabled" if enabled else "disabled"]+=1
    return totals

def matrix_boolean_values(matrix):
    matrix_summary(matrix)
    return {s:{n:v["enabled"] if isinstance(v,dict) else v for n,v in values.items()} for s,values in matrix.items()}

def matrix_enabled_subjects(matrix,name):
    rows=matrix_boolean_values(matrix)
    if name not in next(iter(rows.values())): raise KeyError(name)
    return tuple(s for s,v in rows.items() if v[name])

def matrix_disabled_subjects(matrix,name):
    rows=matrix_boolean_values(matrix)
    if name not in next(iter(rows.values())): raise KeyError(name)
    return tuple(s for s,v in rows.items() if not v[name])

def matrix_subject_features(matrix,subject):
    return tuple(n for n,v in matrix_boolean_values(matrix)[subject].items() if v)

def matrix_feature_ratios(matrix):
    return {k:v["enabled"]/(v["enabled"]+v["disabled"]) for k,v in matrix_summary(matrix).items()}

def matrix_select(matrix,subjects,names):
    rows=matrix_boolean_values(matrix)
    if not isinstance(subjects,(list,tuple)) or not isinstance(names,(list,tuple)) or not subjects or not names or len(set(subjects))!=len(subjects) or len(set(names))!=len(names) or not set(subjects)<=rows.keys() or not set(names)<=next(iter(rows.values())).keys(): raise ValueError("Invalid matrix selection")
    return {s:{n:rows[s][n] for n in names} for s in subjects}

def matrix_changes(before,after):
    a,b=map(matrix_boolean_values,(before,after))
    if a.keys()!=b.keys() or any(a[s].keys()!=b[s].keys() for s in a): raise ValueError("Matrix scopes differ")
    return tuple((s,n,a[s][n],b[s][n]) for s in a for n in a[s] if a[s][n]!=b[s][n])

def matrix_require_enabled(matrix,subject,names):
    rows=matrix_select(matrix,[subject],names)[subject]
    if not all(rows.values()): raise PermissionError("Required feature disabled")
    return tuple(rows)

def matrix_reason_counts(matrix):
    from collections import Counter
    matrix_summary(matrix); result={}
    for row in matrix.values():
        for name,value in row.items():
            if not isinstance(value,dict) or value.get("reason") not in ("ineligible","assignment","rollout"): raise ValueError("Missing reason")
            result.setdefault(name,Counter())[value["reason"]]+=1
    return {k:dict(v) for k,v in result.items()}

def matrix_release_gate(matrix,minimum_ratios):
    ratios=matrix_feature_ratios(matrix)
    if not isinstance(minimum_ratios,dict) or not minimum_ratios.keys()<=ratios.keys() or any(type(v) not in (int,float) or not 0<=v<=1 for v in minimum_ratios.values()): raise ValueError("Invalid gate")
    failed=tuple(k for k,v in minimum_ratios.items() if ratios[k]<v)
    return {"ready":not failed,"failed":failed,"ratios":ratios}
