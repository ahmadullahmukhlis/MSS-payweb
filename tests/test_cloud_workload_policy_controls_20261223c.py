import pytest
from pyweb import cloud as m
@pytest.fixture
def w():return m.Workload('demo','example/app@sha256:'+'a'*64,'demo-secret')

def test_workload_namespace(w):
    assert m.workload_namespace(w,'prod')[0]['metadata']['namespace']=='prod'

def test_resource_quantities(w):
    assert m.resource_quantities(cpu_request=200)['requests']['cpu']=='200m'

def test_workload_resources(w):
    assert m.workload_resources(w,memory_limit=1024)[0]['spec']['template']['spec']['containers'][0]['resources']['limits']['memory']=='1024Mi'

def test_workload_rollout(w):
    assert m.workload_rollout(w,surge=2)[0]['spec']['strategy']['rollingUpdate']['maxSurge']==2

def test_workload_grace(w):
    assert m.workload_grace(w,60)[0]['spec']['template']['spec']['terminationGracePeriodSeconds']==60

def test_workload_with_image(w):
    assert m.workload_with_image(w,'app@sha256:'+'b'*64).image.endswith('b'*64)

def test_workload_with_replicas(w):
    assert m.workload_with_replicas(w,3).replicas==3

def test_workload_manifest_digest(w):
    assert len(m.workload_manifest_digest(w))==64

def test_workload_changes(w):
    assert m.workload_changes(w,m.workload_with_replicas(w,4))['replicas']['after']==4

def test_workload_confirm(w):
    assert m.workload_confirm(w,m.workload_manifest_digest(w))==w.manifests()
