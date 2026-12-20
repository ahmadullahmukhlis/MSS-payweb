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
