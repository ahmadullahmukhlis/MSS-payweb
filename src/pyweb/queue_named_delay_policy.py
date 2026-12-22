"""Enforce trusted per-handler delay limits before delegating to AdmissionQueue."""
from dataclasses import dataclass
from .queue_dispatch_admission import AdmissionQueue

@dataclass(frozen=True)
class JobDelay:
    minimum: int=0
    maximum: int=3600

class ScheduledAdmission:
    def __init__(self,admission,rules):
        if not isinstance(admission,AdmissionQueue) or not isinstance(rules,dict) or not 1<=len(rules)<=200:
            raise ValueError("Invalid job rules")
        for name,rule in rules.items():
            if not isinstance(name,str) or not name or not isinstance(rule,JobDelay) or type(rule.minimum) is not int or type(rule.maximum) is not int or not 0<=rule.minimum<=rule.maximum<=2592000:
                raise ValueError("Invalid job delay rule")
        self.admission,self.rules=admission,dict(rules)
    def delay_bounds(self,name):
        if not isinstance(name,str) or name not in self.rules:raise PermissionError('Job not configured')
        rule=self.rules[name]
        return (rule.minimum,rule.maximum)

    def dispatch_earliest(self,actor,name,payload=None,*,session=None):
        minimum,_=self.delay_bounds(name)
        return self.dispatch(actor,name,payload,delay=minimum,session=session)

    def dispatch(self,actor,name,payload=None,*,delay=0,session=None):
        if not isinstance(name,str) or name not in self.rules:
            raise PermissionError("Job not configured")
        rule=self.rules[name]
        if type(delay) is not int or not rule.minimum<=delay<=rule.maximum:
            raise ValueError("Job delay outside policy")
        return self.admission.dispatch(actor,name,payload,delay=delay,session=session)


def validated_delay(rule):
    if not isinstance(rule,JobDelay) or type(rule.minimum) is not int or type(rule.maximum) is not int or not 0<=rule.minimum<=rule.maximum<=2592000: raise ValueError('Invalid delay policy')
    return rule


def delay_intersection(left,right):
    a,b=map(validated_delay,(left,right));lo=max(a.minimum,b.minimum);hi=min(a.maximum,b.maximum)
    return JobDelay(lo,hi) if lo<=hi else None


def delay_document(rule):
    rule=validated_delay(rule)
    return {'minimum':rule.minimum,'maximum':rule.maximum}


def delay_from_document(row):
    if not isinstance(row,dict) or set(row)!={'minimum','maximum'}: raise ValueError('Invalid delay document')
    return validated_delay(JobDelay(**row))


def delay_permits(rule,seconds):
    rule=validated_delay(rule)
    return type(seconds) is int and rule.minimum<=seconds<=rule.maximum


def delay_at(rule,target,*,now):
    from datetime import datetime,timezone
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in (now,target)): raise ValueError('Aware clock required')
    from math import ceil
    seconds=ceil((target.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())
    if not delay_permits(rule,seconds): raise ValueError('Delay outside policy')
    return seconds


def delay_registry(documents):
    if not isinstance(documents,dict) or not 1<=len(documents)<=200 or any(not isinstance(k,str) or not k for k in documents): raise ValueError('Invalid registry')
    return {k:delay_from_document(v) for k,v in documents.items()}


def delay_restrict(rules,restrictions):
    if not isinstance(rules,dict) or not isinstance(restrictions,dict) or not restrictions.keys()<=rules.keys(): raise ValueError('Invalid restrictions')
    result={k:validated_delay(v) for k,v in rules.items()}
    for k,v in restrictions.items():
        merged=delay_intersection(result[k],v)
        if merged is None: raise ValueError('Disjoint delay policies')
        result[k]=merged
    return result


def delay_plan(rules,requests):
    if not isinstance(rules,dict) or not isinstance(requests,dict) or len(requests)>200: raise ValueError('Invalid plan')
    if any(k not in rules or not delay_permits(rules[k],v) for k,v in requests.items()): raise ValueError('Delay outside policy')
    return dict(requests)


def dispatch_at(admission,actor,name,target,*,now,payload=None,session=None):
    if not isinstance(admission,ScheduledAdmission): raise TypeError('Scheduled admission required')
    lo,hi=admission.delay_bounds(name)
    return admission.dispatch(actor,name,payload,delay=delay_at(JobDelay(lo,hi),target,now=now),session=session)

def delay_width(rule):
    rule=validated_delay(rule)
    return rule.maximum-rule.minimum

def delay_clamp(rule,seconds):
    rule=validated_delay(rule)
    if type(seconds) is not int: raise ValueError('Invalid delay')
    return max(rule.minimum,min(rule.maximum,seconds))

def delay_contains(outer,inner):
    outer,inner=map(validated_delay,(outer,inner))
    return outer.minimum<=inner.minimum and inner.maximum<=outer.maximum

def delay_rule_report(rule,seconds):
    rule=validated_delay(rule)
    if type(seconds) is not int: raise ValueError('Invalid delay')
    return {'allowed':delay_permits(rule,seconds),'minimum':rule.minimum,'maximum':rule.maximum,'requested':seconds}

def delay_registry_document(rules):
    if not isinstance(rules,dict) or not 1<=len(rules)<=200 or any(not isinstance(k,str) or not k for k in rules): raise ValueError('Invalid registry')
    return {k:delay_document(v) for k,v in rules.items()}

def delay_registry_changes(before,after):
    a,b=map(delay_registry_document,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def delay_plan_earliest(rules):
    return {k:v['minimum'] for k,v in delay_registry_document(rules).items()}

def delay_plan_latest(rules):
    return {k:v['maximum'] for k,v in delay_registry_document(rules).items()}

def delay_target_plan(rules,targets,*,now):
    delay_registry_document(rules)
    if not isinstance(targets,dict) or not targets.keys()<=rules.keys(): raise ValueError('Invalid targets')
    return {k:delay_at(rules[k],v,now=now) for k,v in targets.items()}

def delay_plan_report(rules,requests):
    delay_registry_document(rules)
    if not isinstance(requests,dict) or len(requests)>200 or any(not isinstance(k,str) or type(v) is not int for k,v in requests.items()): raise ValueError('Invalid requests')
    return {'allowed':{k:v for k,v in requests.items() if k in rules and delay_permits(rules[k],v)},'denied':tuple(k for k,v in requests.items() if k not in rules or not delay_permits(rules[k],v))}

def scheduled_job_entry(name,payload,target):
    from datetime import datetime
    if not isinstance(name,str) or not name or not isinstance(target,datetime) or target.utcoffset() is None:raise ValueError("Invalid scheduled job")
    return {"name":name,"payload":payload,"target":target}

def scheduled_job_plan(admission,entries,*,now,maximum=100):
    from itertools import islice
    from .queue_transactional_dispatch_batch import encode_payload
    if type(maximum) is not int or not 1<=maximum<=200:raise ValueError("Invalid batch limit")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Too many jobs")
    result=[]
    for entry in rows:
        row=scheduled_job_entry(**entry)
        lo,hi=admission.delay_bounds(row["name"])
        delay=delay_at(JobDelay(lo,hi),row["target"],now=now)
        encode_payload(row["payload"])
        result.append({"name":row["name"],"payload":row["payload"],"delay":delay})
    return tuple(result)

def scheduled_plan_bytes(plan):
    from .queue_transactional_dispatch_batch import encode_payload
    return sum(len(encode_payload(row["payload"])) for row in plan)

def scheduled_plan_budget(plan,maximum):
    if type(maximum) is not int or not 1<=maximum<=16777216 or scheduled_plan_bytes(plan)>maximum:raise ValueError("Scheduled payload budget exceeded")
    return plan

def scheduled_plan_report(plan):
    from collections import Counter
    return {"jobs":len(plan),"bytes":scheduled_plan_bytes(plan),"handlers":dict(Counter(r["name"] for r in plan)),"latest_delay":max((r["delay"] for r in plan),default=None)}

def scheduled_batch_dispatch(admission,actor,entries,*,session,now,maximum=100,max_bytes=1048576):
    if actor is None:raise PermissionError("Actor required")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=scheduled_plan_budget(scheduled_job_plan(admission,entries,now=now,maximum=maximum),max_bytes)
    with session.begin_nested():
        return tuple(admission.dispatch(actor,r["name"],r["payload"],delay=r["delay"],session=session) for r in rows)

def scheduled_batch_transaction(db,admission,actor,entries,**options):
    with db.transaction() as session:return scheduled_batch_dispatch(admission,actor,entries,session=session,**options)

def scheduled_plan_authorize(plan,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["name"],deepcopy(r["payload"]),r["delay"]) is not True for r in plan):raise PermissionError("Schedule denied")
    return plan

def scheduled_authorized_batch(admission,actor,entries,*,session,now,authorize,maximum=100,max_bytes=1048576):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=scheduled_plan_authorize(scheduled_plan_budget(scheduled_job_plan(admission,entries,now=now,maximum=maximum),max_bytes),actor,authorize)
    with session.begin_nested():
        return tuple(admission.dispatch(actor,r["name"],r["payload"],delay=r["delay"],session=session) for r in rows)

def scheduled_plan_fingerprint(plan):
    import json,hashlib
    return hashlib.sha256(json.dumps(plan,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()


def delay_registry_digest(rules):
    import hashlib,json
    return hashlib.sha256(json.dumps(delay_registry_document(rules),sort_keys=True).encode()).hexdigest()

def delay_registry_verify(rules,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(delay_registry_digest(rules),digest):raise ValueError('Policy mismatch')
    return rules

def delay_require_restriction(before,after):
    a,b=map(delay_registry_document,(before,after))
    if not b.keys()<=a.keys() or any(not delay_contains(before[k],after[k]) for k in b):raise ValueError('Policy expanded')
    return after

def delay_plan_slack(rules,requests):
    return {k:rules[k].maximum-v for k,v in delay_plan(rules,requests).items()}

def delay_plan_total(rules,requests):
    return sum(delay_plan(rules,requests).values())

def delay_plan_budget(rules,requests,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid budget')
    rows=delay_plan(rules,requests)
    if sum(rows.values())>maximum:raise ValueError('Delay budget exceeded')
    return rows

def delay_registry_select(rules,names):
    delay_registry_document(rules)
    if not isinstance(names,(list,tuple)) or len(names)>200 or not set(names)<=rules.keys():raise ValueError('Unknown rules')
    return {k:rules[k] for k in names}

def delay_registry_common(left,right):
    delay_registry_document(left);delay_registry_document(right)
    return {k:v for k in left.keys()&right.keys() if (v:=delay_intersection(left[k],right[k])) is not None}

def delay_plan_order(rules,requests):
    rows=delay_plan(rules,requests)
    return tuple(sorted(rows,key=lambda k:(rows[k],k)))

def delay_release_gate(before,after,requests):
    delay_require_restriction(before,after)
    return delay_plan(after,requests)
