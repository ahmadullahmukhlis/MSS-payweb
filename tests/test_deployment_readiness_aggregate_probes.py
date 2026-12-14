from pyweb.deployment_readiness_aggregate_probes import run_probes
def test_probes():
    def fail():raise RuntimeError("private configuration")
    result=run_probes({"database":lambda:True,"cache":fail},clock=lambda:1)
    assert not result["ready"]
    assert result["probes"]["database"]["ready"]
    assert not result["probes"]["cache"]["ready"]
    assert "private" not in str(result)
