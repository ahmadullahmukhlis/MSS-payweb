"""Generate an opt-in Kubernetes Deployment and private ClusterIP Service."""
from dataclasses import dataclass
import re
def _name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?",value):raise ValueError("Invalid Kubernetes name")
    return value

@dataclass(frozen=True)
class Workload:
    name:str
    image:str
    secret:str
    replicas:int=2
    def __post_init__(self):
        _name(self.name);_name(self.secret)
        if not isinstance(self.image,str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,240}@sha256:[a-f0-9]{64}",self.image):raise ValueError("Image must be pinned by digest")
        if type(self.replicas) is not int or not 1<=self.replicas<=20:raise ValueError("Invalid replica count")

    def manifests(self):
        labels={"app.kubernetes.io/name":self.name}
        probe=lambda path:{"httpGet":{"path":path,"port":"http"},"timeoutSeconds":3,"periodSeconds":10,"failureThreshold":3}
        container={"name":"app","image":self.image,"ports":[{"name":"http","containerPort":8000}],
            "env":[{"name":"APP_ENV","value":"production"},{"name":"APP_DEBUG","value":"false"}],
            "envFrom":[{"secretRef":{"name":self.secret}}],
            "readinessProbe":probe("/health/ready"),"livenessProbe":probe("/health/live"),
            "startupProbe":{**probe("/health/live"),"failureThreshold":30},
            "resources":{"requests":{"cpu":"100m","memory":"128Mi"},"limits":{"cpu":"1000m","memory":"512Mi"}},
            "securityContext":{"allowPrivilegeEscalation":False,"capabilities":{"drop":["ALL"]},"readOnlyRootFilesystem":True},
            "volumeMounts":[{"name":"tmp","mountPath":"/tmp"}]}
        deployment={"apiVersion":"apps/v1","kind":"Deployment","metadata":{"name":self.name},
            "spec":{"replicas":self.replicas,"selector":{"matchLabels":labels},
                "strategy":{"type":"RollingUpdate","rollingUpdate":{"maxUnavailable":0,"maxSurge":1}},
                "template":{"metadata":{"labels":labels},"spec":{"automountServiceAccountToken":False,
                    "securityContext":{"runAsNonRoot":True,"seccompProfile":{"type":"RuntimeDefault"}},
                    "terminationGracePeriodSeconds":30,"containers":[container],"volumes":[{"name":"tmp","emptyDir":{}}]}}}}
        service={"apiVersion":"v1","kind":"Service","metadata":{"name":self.name},
            "spec":{"type":"ClusterIP","selector":labels,"ports":[{"name":"http","port":80,"targetPort":"http"}]}}
        return [deployment,service]
