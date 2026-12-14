import pytest
from pyweb.cloud import Workload

def test_private_rolling_deployment():
    deploy,service=Workload("demo","registry.example/demo@sha256:"+"a"*64,"demo-env").manifests()
    spec=deploy["spec"]["template"]["spec"]
    container=spec["containers"][0]
    assert spec["automountServiceAccountToken"] is False
    assert container["readinessProbe"]["httpGet"]["path"]=="/health/ready"
    assert container["envFrom"]==[{"secretRef":{"name":"demo-env"}}]
    assert service["spec"]["type"]=="ClusterIP"
    assert deploy["spec"]["strategy"]["rollingUpdate"]["maxUnavailable"]==0
    with pytest.raises(ValueError):Workload("demo","app:latest","demo-env")
