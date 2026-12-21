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
