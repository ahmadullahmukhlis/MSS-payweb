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

def workload_namespace(workload,namespace):
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    _name(namespace)
    rows=workload.manifests()
    for row in rows:row['metadata']['namespace']=namespace
    return rows

def resource_quantities(*,cpu_request=100,cpu_limit=1000,memory_request=128,memory_limit=512):
    if any(type(v) is not int for v in (cpu_request,cpu_limit,memory_request,memory_limit)) or not 1<=cpu_request<=cpu_limit<=64000 or not 16<=memory_request<=memory_limit<=262144:raise ValueError('Invalid resource limits')
    return {'requests':{'cpu':f'{cpu_request}m','memory':f'{memory_request}Mi'},'limits':{'cpu':f'{cpu_limit}m','memory':f'{memory_limit}Mi'}}

def workload_resources(workload,**options):
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    rows=workload.manifests();rows[0]['spec']['template']['spec']['containers'][0]['resources']=resource_quantities(**options)
    return rows

def workload_rollout(workload,*,surge=1,unavailable=0):
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    if type(surge) is not int or type(unavailable) is not int or not 0<=surge<=20 or not 0<=unavailable<workload.replicas or surge+unavailable==0:raise ValueError('Invalid rollout policy')
    rows=workload.manifests();rows[0]['spec']['strategy']['rollingUpdate']={'maxUnavailable':unavailable,'maxSurge':surge}
    return rows

def workload_grace(workload,seconds):
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    if type(seconds) is not int or not 10<=seconds<=600:raise ValueError('Invalid grace period')
    rows=workload.manifests();rows[0]['spec']['template']['spec']['terminationGracePeriodSeconds']=seconds
    return rows

def workload_with_image(workload,image):
    from dataclasses import replace
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    return replace(workload,image=image)

def workload_with_replicas(workload,replicas):
    from dataclasses import replace
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    return replace(workload,replicas=replicas)

def workload_manifest_digest(workload):
    import json,hashlib
    if not isinstance(workload,Workload):raise TypeError('Workload required')
    return hashlib.sha256(json.dumps(workload.manifests(),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def workload_changes(before,after):
    if not isinstance(before,Workload) or not isinstance(after,Workload):raise TypeError('Workload required')
    return {k:{'before':getattr(before,k),'after':getattr(after,k)} for k in ('name','image','secret','replicas') if getattr(before,k)!=getattr(after,k)}

def workload_confirm(workload,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(workload_manifest_digest(workload),expected):raise ValueError('Manifest changed')
    return workload.manifests()
