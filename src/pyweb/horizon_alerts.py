"""Evaluate operational alerts against existing durable queue history."""
from dataclasses import dataclass
from .queue_history import history

@dataclass(frozen=True)
class AlertPolicy:
    minimum_attempts: int = 20
    failure_percent: int = 10
    retry_percent: int = 25
    max_average_runtime_ms: int = 30000
    def __post_init__(self):
        for name, low, high in (("minimum_attempts",1,100000000),("failure_percent",1,100),
            ("retry_percent",1,100),("max_average_runtime_ms",1,86400000)):
            value=getattr(self,name)
            if type(value) is not int or not low<=value<=high:
                raise ValueError(f"Invalid {name}")

def evaluate(report, policy=AlertPolicy()):
    if not isinstance(policy,AlertPolicy):raise TypeError('Expected policy')
    points=validate_alert_report(report)['points']
    totals={k:sum(p[k] for p in points) for k in ("done","failed","retried")}
    attempts=sum(totals.values())
    alerts=[]
    if attempts>=policy.minimum_attempts:
        if totals["failed"]*100>=attempts*policy.failure_percent:
            alerts.append("failure-rate")
        if totals["retried"]*100>=attempts*policy.retry_percent:
            alerts.append("retry-rate")
        average=report.get("average_runtime_ms")
        if average is not None and average>=policy.max_average_runtime_ms:
            alerts.append("average-runtime")
    return {"attempts":attempts,"totals":totals,"alerts":alerts,
            "sufficient_samples":attempts>=policy.minimum_attempts}

def inspect_queue(db, *, minutes=60, policy=AlertPolicy()):
    if type(minutes) is not int or not 1<=minutes<=1440:raise ValueError('Invalid history window')
    if not isinstance(policy,AlertPolicy):raise TypeError('Expected policy')
    return evaluate(history(db,minutes=minutes),policy)

def validate_alert_report(report,*,maximum=1440):
    import math
    if not isinstance(report,dict) or type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(report.get('points'),(list,tuple)) or len(report['points'])>maximum:raise ValueError('Invalid alert report')
    for point in report['points']:
        if not isinstance(point,dict) or any(type(point.get(k)) is not int or not 0<=point[k]<2**63 for k in ('done','failed','retried')):raise ValueError('Invalid attempt counts')
    value=report.get('average_runtime_ms')
    if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value<0):raise ValueError('Invalid runtime')
    return report

def alert_rates(report):
    row=evaluate(validate_alert_report(report));n=row['attempts']
    return {'failure':row['totals']['failed']/n if n else 0.0,'retry':row['totals']['retried']/n if n else 0.0}

def checked_alerts(report,policy=AlertPolicy()):
    if not isinstance(policy,AlertPolicy):raise TypeError('Expected policy')
    return evaluate(validate_alert_report(report),policy)

def alert_thresholds(policy=AlertPolicy()):
    if not isinstance(policy,AlertPolicy):raise TypeError('Expected policy')
    return {'failure-rate':policy.failure_percent,'retry-rate':policy.retry_percent,'average-runtime':policy.max_average_runtime_ms}

def alert_margins(report,policy=AlertPolicy()):
    row=checked_alerts(report,policy);rates=alert_rates(report);average=report.get('average_runtime_ms')
    return {'failure-rate':rates['failure']*100-policy.failure_percent,'retry-rate':rates['retry']*100-policy.retry_percent,'average-runtime':None if average is None else average-policy.max_average_runtime_ms,'sufficient_samples':row['sufficient_samples']}

def alert_windows(reports,policy=AlertPolicy()):
    from collections.abc import Mapping
    if not isinstance(reports,Mapping) or not 1<=len(reports)<=100 or any(not isinstance(k,str) or not 1<=len(k)<=200 or any(ord(c)<32 or ord(c)==127 for c in k) for k in reports):raise ValueError('Invalid alert windows')
    return {k:checked_alerts(v,policy) for k,v in reports.items()}

def persistent_alerts(reports,*,minimum_windows=2,policy=AlertPolicy()):
    rows=alert_windows(reports,policy)
    if type(minimum_windows) is not int or not 1<=minimum_windows<=len(rows):raise ValueError('Invalid window threshold')
    return tuple(k for k in alert_thresholds(policy) if sum(k in v['alerts'] for v in rows.values())>=minimum_windows)

def alert_transitions(previous,current,policy=AlertPolicy()):
    a=set(checked_alerts(previous,policy)['alerts']);current_result=checked_alerts(current,policy)
    if not current_result['sufficient_samples']:
        return {'new':(), 'resolved':(), 'continuing':tuple(sorted(a))}
    b=set(current_result['alerts'])
    return {'new':tuple(sorted(b-a)),'resolved':tuple(sorted(a-b)),'continuing':tuple(sorted(a&b))}

def require_queue_healthy(report,policy=AlertPolicy(),*,require_samples=True):
    if type(require_samples) is not bool:raise ValueError('Invalid sample policy')
    row=checked_alerts(report,policy)
    if row['alerts'] or require_samples and not row['sufficient_samples']:raise RuntimeError('Queue health gate failed')
    return row

def inspect_queue_windows(db,windows,*,policy=AlertPolicy()):
    if not isinstance(windows,(tuple,list)) or not 1<=len(windows)<=20 or any(type(v) is not int or not 1<=v<=1440 for v in windows) or len(set(windows))!=len(windows):raise ValueError('Invalid history windows')
    return {str(minutes):checked_alerts(history(db,minutes=minutes),policy) for minutes in windows}


def consecutive_alerts(reports,*,minimum_windows=2,policy=AlertPolicy()):
    """Use input order, requiring a consecutive sufficient-sample alert streak."""
    rows=alert_windows(reports,policy)
    if type(minimum_windows) is not int or not 1<=minimum_windows<=len(rows):
        raise ValueError("Invalid window threshold")
    streaks=dict.fromkeys(alert_thresholds(policy),0)
    peaks=dict(streaks)
    for row in rows.values():
        for key in streaks:
            streaks[key]=streaks[key]+1 if row["sufficient_samples"] and key in row["alerts"] else 0
            peaks[key]=max(peaks[key],streaks[key])
    return {"active":tuple(k for k,v in streaks.items() if v>=minimum_windows),
            "streaks":streaks,"longest":peaks}
