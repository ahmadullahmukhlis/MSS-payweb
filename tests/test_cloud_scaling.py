import pytest
from pyweb.cloud import Workload
from pyweb.cloud_scaling import manifests
def test_autoscaling_targets_and_budget():
    workload=Workload("demo","registry.example.org/demo@sha256:"+"a"*64,"demo-secret")
    deployment,service,hpa,pdb=manifests(workload,minimum=3,maximum=8,min_available=2)
    assert "replicas" not in deployment["spec"]
    assert service["spec"]["type"]=="ClusterIP"
    assert hpa["spec"]["scaleTargetRef"]["name"]=="demo"
    assert hpa["spec"]["minReplicas"]==3
    assert pdb["spec"]["minAvailable"]==2
    assert pdb["spec"]["selector"]==deployment["spec"]["selector"]
    with pytest.raises(ValueError):manifests(workload,minimum=2,min_available=2)
