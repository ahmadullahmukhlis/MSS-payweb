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
