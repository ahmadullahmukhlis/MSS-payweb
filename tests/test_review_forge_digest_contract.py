import pytest
from pyweb import forge_workers

@pytest.mark.parametrize("digest",["a"*65,"G"*64,"é"*64,None])
def test_invalid_digest_preflight(monkeypatch,digest):
    def fail(*args,**kwargs):pytest.fail("unexpected plan rendering")
    monkeypatch.setattr(forge_workers,"worker_unit_plan_digest",fail)
    with pytest.raises(ValueError,match="digest"):
        forge_workers.worker_unit_require_digest(None,digest)
