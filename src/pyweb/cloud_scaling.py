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
