import pytest
from pyweb.queue_job_payload_envelope import JobPayload
def test_payload():
    data={"a":[1]}
    job=JobPayload.build("send",data)
    data["a"].append(2)
    assert job.decode()=={"a":[1]}
    assert job.name=="send"
    assert JobPayload.build("x",{}).encoded==b"{}"
    with pytest.raises(ValueError): JobPayload.build("x",{"a":1},maximum=2)
    with pytest.raises(ValueError): JobPayload.build("x",{"a":float("nan")})
