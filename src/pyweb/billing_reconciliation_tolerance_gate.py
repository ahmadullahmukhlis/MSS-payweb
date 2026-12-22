"""Use ledger reconciliation but assess each exception, not only net differences."""
from itertools import islice
import re
from .billing_ledger_validation import reconcile
def reconciliation_gate(expected,actual,*,tolerances,maximum=1000):
    if not isinstance(tolerances,dict) or not 1<=len(tolerances)<=100 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Z]{3}",k) or type(v) is not int or not 0<=v<=10**15 for k,v in tolerances.items()) or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid reconciliation policy")
    left=list(islice(expected,maximum+1));right=list(islice(actual,maximum+1))
    if len(left)>maximum or len(right)>maximum: raise ValueError("Ledger inventory exceeded")
    result=reconcile(left,right)
    if not set(result["difference_minor"])<=tolerances.keys(): raise ValueError("Unconfigured currency")
    accepted=[];rejected=[]
    for item in result["exceptions"]:
        a,b=item["expected"],item["actual"]
        within=a is not None and b is not None and a[0]==b[0] and abs(a[1]-b[1])<=tolerances[a[0]]
        (accepted if within else rejected).append(item["reference"])
    return {"ready":not rejected,"matched":tuple(result["matched"]),"within_tolerance":tuple(accepted),"rejected":tuple(rejected),"difference_minor":result["difference_minor"]}


def cumulative_reconciliation_gate(expected,actual,*,tolerances,aggregate_tolerances,maximum=1000):
    """Gate both individual exceptions and cumulative absolute discrepancies."""
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid ledger inventory budget")
    if (not isinstance(tolerances,dict) or not isinstance(aggregate_tolerances,dict)
        or set(aggregate_tolerances)!=set(tolerances)
        or any(type(v) is not int or not 0<=v<=10**19 for v in aggregate_tolerances.values())):
        raise ValueError("Invalid aggregate tolerances")
    left=list(islice(expected,maximum+1))
    right=list(islice(actual,maximum+1))
    gate=reconciliation_gate(left,right,tolerances=tolerances,maximum=maximum)
    totals=dict.fromkeys(tolerances,0)
    for item in reconcile(left,right)["exceptions"]:
        a,b=item["expected"],item["actual"]
        if a is not None and b is not None and a[0]==b[0]:
            totals[a[0]]+=abs(a[1]-b[1])
        else:
            if a is not None: totals[a[0]]+=abs(a[1])
            if b is not None: totals[b[0]]+=abs(b[1])
    exceeded=tuple(sorted(c for c,v in totals.items() if v>aggregate_tolerances[c]))
    return {**gate,"ready":gate["ready"] and not exceeded,
            "absolute_difference_minor":dict(sorted(totals.items())),
            "aggregate_exceeded":exceeded}

def tolerance_policy(tolerances):
    if not isinstance(tolerances,dict) or not 1<=len(tolerances)<=100 or any(not isinstance(k,str) or not re.fullmatch(r'[A-Z]{3}',k) or type(v) is not int or not 0<=v<=10**15 for k,v in tolerances.items()): raise ValueError('Invalid tolerances')
    return dict(tolerances)

def tolerance_currencies(tolerances):
    return tuple(sorted(tolerance_policy(tolerances)))

def tolerance_change_report(previous,current):
    a,b=map(tolerance_policy,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def gate_exception_count(report):
    return len(report['within_tolerance'])+len(report['rejected'])

def gate_reference_count(report):
    return len(report['matched'])+gate_exception_count(report)

def gate_acceptance_ratio(report):
    from fractions import Fraction
    count=gate_reference_count(report)
    return Fraction(len(report['matched'])+len(report['within_tolerance']),count) if count else None

def require_reconciliation_gate(expected,actual,**options):
    row=reconciliation_gate(expected,actual,**options)
    if not row['ready']: raise RuntimeError('Reconciliation gate failed')
    return row

def require_cumulative_gate(expected,actual,**options):
    row=cumulative_reconciliation_gate(expected,actual,**options)
    if not row['ready']: raise RuntimeError('Aggregate reconciliation gate failed')
    return row

def gate_aggregate_remaining(report,aggregate_tolerances):
    if not isinstance(aggregate_tolerances,dict) or aggregate_tolerances.keys()!=report['absolute_difference_minor'].keys() or any(type(v) is not int or v<0 for v in aggregate_tolerances.values()): raise ValueError('Invalid aggregate tolerances')
    return {k:max(0,v-report['absolute_difference_minor'][k]) for k,v in aggregate_tolerances.items()}

def gate_summary(report):
    return {'references':gate_reference_count(report),'exceptions':gate_exception_count(report),'rejected':len(report['rejected']),'ready':report['ready']}

def reconciliation_review_policy(tolerances,aggregate_tolerances):
    individual=tolerance_policy(tolerances)
    if not isinstance(aggregate_tolerances,dict) or aggregate_tolerances.keys()!=individual.keys() or any(type(v) is not int or not 0<=v<=10**19 for v in aggregate_tolerances.values()):raise ValueError("Invalid aggregate policy")
    return {"tolerances":individual,"aggregate_tolerances":dict(aggregate_tolerances)}

def reconciliation_review_rows(expected,actual,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    left=tuple(islice(expected,maximum+1));right=tuple(islice(actual,maximum+1))
    if len(left)>maximum or len(right)>maximum:raise ValueError("Ledger inventory exceeded")
    result=reconcile(left,right)
    return tuple({"reference":r["reference"],"expected":r["expected"],"actual":r["actual"]} for r in result["exceptions"])

def reconciliation_exception_kind(row):
    a,b=row["expected"],row["actual"]
    if a is None:return "unexpected"
    if b is None:return "missing"
    return "currency" if a[0]!=b[0] else "amount"

def reconciliation_exception_counts(rows):
    from collections import Counter
    return dict(Counter(reconciliation_exception_kind(r) for r in rows))

def reconciliation_review_preview(expected,actual,policy,*,maximum=1000):
    policy=reconciliation_review_policy(**policy)
    left=tuple(islice(expected,maximum+1));right=tuple(islice(actual,maximum+1))
    report=cumulative_reconciliation_gate(left,right,**policy,maximum=maximum)
    rows=reconciliation_review_rows(left,right,maximum=maximum)
    return {"gate":report,"exceptions":rows,"policy":policy}

def reconciliation_review_digest(preview):
    import hashlib,json
    return hashlib.sha256(json.dumps(preview,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def reconciliation_review_confirm(expected,actual,policy,digest,*,maximum=1000):
    import hmac
    result=reconciliation_review_preview(expected,actual,policy,maximum=maximum)
    if not isinstance(digest,str) or not digest.isascii() or not hmac.compare_digest(reconciliation_review_digest(result),digest):raise ValueError("Reconciliation changed")
    return result

def reconciliation_review_authorize(preview,*,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize) or sync_call(authorize,actor,deepcopy(preview)) is not True:raise PermissionError("Review denied")
    return preview

def reconciliation_review_release(preview,*,actor,authorize):
    result=reconciliation_review_authorize(preview,actor=actor,authorize=authorize)
    if not result["gate"]["ready"]:raise RuntimeError("Unresolved reconciliation exceptions")
    return {"digest":reconciliation_review_digest(result),"summary":gate_summary(result["gate"])}

def reconciliation_review_report(preview):
    return {**gate_summary(preview["gate"]),"kinds":reconciliation_exception_counts(preview["exceptions"]),"digest":reconciliation_review_digest(preview)}


def tolerance_policy_digest(tolerances):
    import hashlib,json
    return hashlib.sha256(json.dumps(tolerance_policy(tolerances),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def tolerance_require_digest(tolerances,expected):
    import hmac
    rows=tolerance_policy(tolerances)
    if not isinstance(expected,str) or not hmac.compare_digest(tolerance_policy_digest(rows),expected):raise ValueError('Tolerance policy changed')
    return rows

def tolerance_policy_merge(left,right):
    a,b=map(tolerance_policy,(left,right))
    if any(a[k]!=b[k] for k in a.keys()&b.keys()):raise ValueError('Conflicting tolerance')
    return tolerance_policy({**a,**b})

def tolerance_policy_tighten(previous,current):
    a,b=map(tolerance_policy,(previous,current))
    if a.keys()!=b.keys() or any(b[k]>a[k] for k in a):raise ValueError('Tolerance expanded')
    return b

def gate_validate_report(report):
    if not isinstance(report,dict) or any(k not in report for k in ('matched','within_tolerance','rejected','ready','difference_minor')) or type(report['ready']) is not bool:raise ValueError('Invalid gate report')
    rows=[]
    for k in ('matched','within_tolerance','rejected'):
        v=report[k]
        if not isinstance(v,(tuple,list)) or len(v)>10000 or any(not isinstance(x,str) or not x for x in v):raise ValueError('Invalid references')
        rows.extend(v)
    if len(rows)!=len(set(rows)) or report['ready'] and report['rejected']:raise ValueError('Inconsistent gate')
    d=report['difference_minor']
    if not isinstance(d,dict) or any(not isinstance(k,str) or not re.fullmatch(r'[A-Z]{3}',k) or type(v) is not int for k,v in d.items()):raise ValueError('Invalid differences')
    return report

def gate_reference_status(report):
    row=gate_validate_report(report)
    return {v:k for k in ('matched','within_tolerance','rejected') for v in row[k]}

def gate_status_changes(previous,current):
    a,b=map(gate_reference_status,(previous,current))
    return {k:(a.get(k),b.get(k)) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}

def gate_require_acceptance(report,*,numerator,denominator):
    from fractions import Fraction
    if type(numerator) is not int or type(denominator) is not int or not 0<=numerator<=denominator or denominator<1:raise ValueError('Invalid acceptance target')
    ratio=gate_acceptance_ratio(gate_validate_report(report))
    if ratio is None or ratio<Fraction(numerator,denominator):raise RuntimeError('Acceptance target not met')
    return ratio

def gate_require_no_regression(previous,current):
    a,b=map(gate_reference_status,(previous,current))
    if any(v!='rejected' and b.get(k) in (None,'rejected') for k,v in a.items()):raise RuntimeError('Reconciliation regressed')
    return gate_status_changes(previous,current)

def gate_audit_document(report,tolerances):
    row=gate_validate_report(report);policy=tolerance_policy(tolerances)
    if not row['difference_minor'].keys()<=policy.keys():raise ValueError('Unknown currency')
    return {'policy_digest':tolerance_policy_digest(policy),'summary':gate_summary(row),'references':gate_reference_status(row),'difference_minor':dict(row['difference_minor'])}
