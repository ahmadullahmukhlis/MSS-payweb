"""Explain feature decisions without exposing unrelated assignments."""
from .pennant import Features
from .orm_tools import sync_call
from .persistent_feature_assignments import Assignments,FeatureAssignment

def explain_feature(features,actor,name,subject,principal,authorize):
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and authorization policy required")
    Assignments.validate(name,subject)
    if name not in features.definitions:raise ValueError("Unknown feature")
    if actor is None or sync_call(authorize,actor,name,subject) is not True:
        raise PermissionError("Feature explanation denied")
    definition=features.definitions[name]
    if sync_call(definition.eligible,principal) is not True:
        return {"feature":name,"active":False,"reason":"ineligible"}
    with features.db.transaction() as s:
        row=s.get(FeatureAssignment,(name,subject))
        if row is not None:
            return {"feature":name,"active":row.enabled,"reason":"override"}
    return {"feature":name,"active":features.rollout.bucket(name,subject)<definition.basis_points,
            "reason":"rollout"}

def validate_feature_explanations(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>100:raise ValueError('Invalid explanation inventory')
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'feature','active','reason'} or not isinstance(row['feature'],str) or not row['feature'] or row['feature'] in result or type(row['active']) is not bool or row['reason'] not in ('ineligible','override','rollout') or row['reason']=='ineligible' and row['active']:raise ValueError('Invalid explanation')
        result[row['feature']]=dict(row)
    return result

def explanation_reason_counts(rows):
    from collections import Counter
    return dict(Counter(v['reason'] for v in validate_feature_explanations(rows).values()))

def explanation_active(rows):
    return tuple(k for k,v in validate_feature_explanations(rows).items() if v['active'])

def explanation_overridden(rows):
    return tuple(k for k,v in validate_feature_explanations(rows).items() if v['reason']=='override')

def explanation_changes(before,after):
    a,b=validate_feature_explanations(before),validate_feature_explanations(after)
    if a.keys()!=b.keys():raise ValueError('Feature inventory mismatch')
    return {k:{'before':a[k],'after':b[k]} for k in a if a[k]!=b[k]}

def require_explanation_states(rows,expected):
    actual=validate_feature_explanations(rows)
    if not isinstance(expected,dict) or any(type(v) is not bool or k not in actual for k,v in expected.items()):raise ValueError('Invalid expected states')
    if any(actual[k]['active'] is not v for k,v in expected.items()):raise RuntimeError('Feature decision mismatch')
    return actual

def explain_feature_batch(features,actor,names,subject,principal,authorize):
    if not isinstance(features,Features) or not callable(authorize):raise TypeError('Feature catalog and policy required')
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or n not in features.definitions for n in names) or len(set(names))!=len(names):raise ValueError('Invalid feature selection')
    for name in names:Assignments.validate(name,subject)
    if actor is None or any(sync_call(authorize,actor,n,subject) is not True for n in names):raise PermissionError('Feature explanation denied')
    return _explanation_rows(features.decisions(subject,principal,names=tuple(names)))

def explanation_report(rows):
    actual=validate_feature_explanations(rows)
    return {'count':len(actual),'active':explanation_active(rows),'overridden':explanation_overridden(rows),'reasons':explanation_reason_counts(rows)}

def inspect_feature_decisions(features,actor,names,subject,principal,authorize):
    return explanation_report(explain_feature_batch(features,actor,names,subject,principal,authorize))

def explanation_flag_snapshot(rows):
    return {k:v['active'] for k,v in validate_feature_explanations(rows).items()}


def _explanation_rows(decisions):
    return tuple({"feature":name,"active":row["enabled"],
                  "reason":"override" if row["reason"]=="assignment" else row["reason"]}
                 for name,row in decisions.items())

def explain_subject_matrix(features,actor,names,subjects,authorize):
    """Preauthorize every subject-feature pair, then read assignments once."""
    if not isinstance(features,Features) or not callable(authorize):
        raise TypeError("Feature catalog and policy required")
    if (not isinstance(names,(list,tuple)) or not 1<=len(names)<=100
            or any(not isinstance(n,str) or n not in features.definitions for n in names)
            or len(set(names))!=len(names)
            or not isinstance(subjects,(list,tuple)) or not 1<=len(subjects)<=500
            or len(names)*len(subjects)>5000):
        raise ValueError("Invalid explanation matrix")
    names=tuple(names)
    rows=[]
    seen=set()
    for entry in subjects:
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:
            raise ValueError("Invalid subject entry")
        subject,principal=entry
        for name in names:Assignments.validate(name,subject)
        if subject in seen:raise ValueError("Duplicate subject")
        seen.add(subject)
        rows.append((subject,principal))
    if actor is None or any(sync_call(authorize,actor,name,subject) is not True
                            for subject,_ in rows for name in names):
        raise PermissionError("Feature explanation denied")
    matrix=features.subject_decisions(rows,names=names)
    return {subject:_explanation_rows(decisions) for subject,decisions in matrix.items()}
