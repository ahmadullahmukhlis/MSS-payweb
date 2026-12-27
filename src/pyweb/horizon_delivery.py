"""Durable transition-only Horizon alert notifications."""
import time,re
from sqlalchemy import String,Boolean,BigInteger,select
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .horizon_alerts import inspect_queue,AlertPolicy
class AlertState(Model):
    __tablename__="pyweb_horizon_alert_state"
    namespace:Mapped[str]=mapped_column(String(80),primary_key=True)
    code:Mapped[str]=mapped_column(String(40),primary_key=True)
    active:Mapped[bool]=mapped_column(Boolean)
    observed_at:Mapped[int]=mapped_column(BigInteger)
CODES=("failure-rate","retry-rate","average-runtime")
def publish(queue,job,*,namespace="default",minutes=60,policy=AlertPolicy()):
    if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",namespace) or not isinstance(job,str) or job not in queue.handlers:raise ValueError("Configured queue and namespace required")
    if not queue.history_enabled:raise ValueError("Queue history required")
    # Capture the observation before querying history; reject stale concurrent observations.
    stamp=time.time_ns()//1000
    report=inspect_queue(queue.db,minutes=minutes,policy=policy)
    if not report["sufficient_samples"]:return []
    alerts=set(alert_code_selection(report['alerts'])) if report['alerts'] else set()
    for attempt in range(2):
        try:
            with queue.db.transaction() as s:
                result=[]
                for code in CODES:
                    row=s.get(AlertState,(namespace,code),with_for_update=True);active=code in alerts
                    if row is not None and row.observed_at>=stamp:continue
                    previous=row.active if row else False
                    if row is None:s.add(AlertState(namespace=namespace,code=code,active=active,observed_at=stamp));s.flush()
                    else:row.active=active;row.observed_at=stamp
                    if active!=previous:
                        payload={"namespace":namespace,"code":code,"active":active,"observed_at":stamp}
                        queue.dispatch(job,payload,session=s);result.append(payload)
                return result
        except IntegrityError:
            if attempt:raise

def alert_namespace(namespace):
    if not isinstance(namespace,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',namespace):raise ValueError('Invalid alert namespace')
    return namespace

def alert_code_selection(codes):
    if not isinstance(codes,(tuple,list)) or not codes or len(codes)>len(CODES) or any(c not in CODES for c in codes) or len(set(codes))!=len(codes):raise ValueError('Invalid alert codes')
    return tuple(codes)

from .orm_tools import sync_call

def alert_state_inventory(db,namespace,actor,authorize,*,codes=CODES):
    namespace=alert_namespace(namespace);codes=alert_code_selection(codes)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,namespace) is not True:raise PermissionError('Alert namespace denied')
    with db.transaction() as s:
        rows=s.scalars(select(AlertState).where(AlertState.namespace==namespace,AlertState.code.in_(codes))).all()
        return tuple({'code':r.code,'active':r.active,'observed_at':r.observed_at} for r in sorted(rows,key=lambda v:v.code))

def validate_alert_states(states):
    if not isinstance(states,(list,tuple)) or len(states)>len(CODES):raise ValueError('Invalid alert states')
    seen=set()
    for row in states:
        if not isinstance(row,dict) or set(row)!={'code','active','observed_at'} or row['code'] not in CODES or row['code'] in seen or type(row['active']) is not bool or type(row['observed_at']) is not int or not 0<=row['observed_at']<2**63:raise ValueError('Invalid state')
        seen.add(row['code'])
    return tuple(dict(r) for r in states)

def active_alert_codes(states):
    return tuple(r['code'] for r in validate_alert_states(states) if r['active'])

def alert_state_missing(states,*,codes=CODES):
    known={r['code'] for r in validate_alert_states(states)}
    return tuple(c for c in alert_code_selection(codes) if c not in known)

def alert_state_staleness(states,*,now,maximum_age):
    if any(type(v) is not int or not 0<=v<2**63 for v in (now,maximum_age)):raise ValueError('Invalid observation budget')
    rows=validate_alert_states(states)
    if any(r['observed_at']>now for r in rows):raise ValueError('Future observation')
    return tuple(r['code'] for r in rows if now-r['observed_at']>maximum_age)

def alert_state_diff(before,after):
    a,b=({r['code']:r for r in validate_alert_states(v)} for v in (before,after))
    return {'activated':tuple(k for k,r in b.items() if r['active'] and not a.get(k,{}).get('active',False)),'resolved':tuple(k for k,r in a.items() if r['active'] and k in b and not b[k]['active']),'missing':tuple(k for k in a if k not in b)}

def alert_state_report(states,*,now,maximum_age,codes=CODES):
    return {'active':active_alert_codes(states),'missing':alert_state_missing(states,codes=codes),'stale':alert_state_staleness(states,now=now,maximum_age=maximum_age)}

def require_alert_state_ready(states,**options):
    report=alert_state_report(states,**options)
    if any(report.values()):raise RuntimeError('Alert state readiness gate failed')
    return report


def alert_observation_summary(states,*,now):
    if type(now) is not int or not 0<=now<2**63:raise ValueError('Invalid observation clock')
    rows=validate_alert_states(states)
    if any(r['observed_at']>now for r in rows):raise ValueError('Future observation')
    ages={r['code']:now-r['observed_at'] for r in rows}
    return {'ages':ages,'oldest_age':max(ages.values(),default=None),'newest_age':min(ages.values(),default=None),'active_count':sum(r['active'] for r in rows)}
