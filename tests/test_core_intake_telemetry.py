import asyncio
import pytest
from pyweb.http_body_admission_capacity import BodyAdmissionCapacity

@pytest.mark.parametrize("key",["admitted","completed","peak_active","peak_reserved_bytes","remaining_active"])
def test_initial_statistics(key):
    async def app(scope,receive,send):pass
    # The admission policy is keyed by method and path.
    from pyweb.http_body_deadline import intake_routes
    routes={("POST","/upload"):{"max_bytes":100,"timeout":1}}
    m=BodyAdmissionCapacity(app,routes=routes)
    assert m.statistics()[key]==(16 if key=="remaining_active" else 0)
