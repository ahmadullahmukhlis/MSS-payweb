"""Generate opt-in autoscaling and voluntary disruption policies."""
from .cloud import Workload
def manifests(workload,*,minimum=2,maximum=10,cpu_percent=70,min_available=1):
    if not isinstance(workload,Workload):raise TypeError("Workload required")
    if any(type(v) is not int for v in (minimum,maximum,cpu_percent,min_available)) or not 2<=minimum<=maximum<=20 or not 20<=cpu_percent<=90 or not 1<=min_available<minimum:raise ValueError("Invalid scaling policy")
    result=workload.manifests()
    deployment=result[0]
    # Once an HPA controls replicas, avoid resetting replicas on subsequent applies.
    deployment["spec"].pop("replicas",None)
    labels={"app.kubernetes.io/name":workload.name}
    result.append({"apiVersion":"autoscaling/v2","kind":"HorizontalPodAutoscaler","metadata":{"name":workload.name},
        "spec":{"scaleTargetRef":{"apiVersion":"apps/v1","kind":"Deployment","name":workload.name},
        "minReplicas":minimum,"maxReplicas":maximum,
        "metrics":[{"type":"Resource","resource":{"name":"cpu","target":{"type":"Utilization","averageUtilization":cpu_percent}}}],
        "behavior":{"scaleDown":{"stabilizationWindowSeconds":300}}}})
    result.append({"apiVersion":"policy/v1","kind":"PodDisruptionBudget","metadata":{"name":workload.name},
        "spec":{"minAvailable":min_available,"selector":{"matchLabels":labels}}})
    return result

def scaling_policy(*,minimum=2,maximum=10,cpu_percent=70,min_available=1):
    if any(type(v) is not int for v in (minimum,maximum,cpu_percent,min_available)) or not 2<=minimum<=maximum<=20 or not 20<=cpu_percent<=90 or not 1<=min_available<minimum:raise ValueError('Invalid scaling policy')
    return dict(minimum=minimum,maximum=maximum,cpu_percent=cpu_percent,min_available=min_available)

def scaling_capacity(**policy):
    p=scaling_policy(**policy)
    return {'headroom':p['maximum']-p['minimum'],'disruptions':p['minimum']-p['min_available']}

def scaling_recommendation(replicas,observed_cpu,**policy):
    import math
    p=scaling_policy(**policy)
    if type(replicas) is not int or not 1<=replicas<=20 or type(observed_cpu) not in (int,float) or not math.isfinite(observed_cpu) or not 0<=observed_cpu<=10000:raise ValueError('Invalid observation')
    return max(p['minimum'],min(p['maximum'],math.ceil(replicas*observed_cpu/p['cpu_percent'])))

def scaling_changes(before,after):
    a,b=scaling_policy(**before),scaling_policy(**after)
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

def scaling_stabilization(workload,*,seconds=300,**policy):
    if type(seconds) is not int or not 0<=seconds<=3600:raise ValueError('Invalid stabilization window')
    rows=manifests(workload,**policy);rows[2]['spec']['behavior']['scaleDown']['stabilizationWindowSeconds']=seconds
    return rows

def scaling_namespace(workload,namespace,**policy):
    from .cloud import _name
    _name(namespace);rows=manifests(workload,**policy)
    for row in rows:row['metadata']['namespace']=namespace
    return rows

def scaling_digest(workload,**policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(manifests(workload,**policy),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def scaling_confirm(workload,expected,**policy):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(scaling_digest(workload,**policy),expected):raise ValueError('Scaling configuration changed')
    return manifests(workload,**policy)

def scaling_target_report(workload,replicas,observed_cpu,**policy):
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    p=scaling_policy(**policy);desired=scaling_recommendation(replicas,observed_cpu,**p)
    return {'workload':workload.name,'current':replicas,'desired':desired,'delta':desired-replicas,'at_limit':desired==p['maximum']}

def scaling_require_availability(replicas,unavailable,**policy):
    p=scaling_policy(**policy)
    if type(replicas) is not int or not p['minimum']<=replicas<=p['maximum'] or type(unavailable) is not int or not 0<=unavailable<=replicas:raise ValueError('Invalid availability')
    if replicas-unavailable<p['min_available']:raise RuntimeError('Availability budget exceeded')
    return replicas-unavailable
