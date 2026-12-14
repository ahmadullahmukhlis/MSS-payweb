import pytest,httpx
from pyweb.testing_httpx_request_contract import ContractTransport,ExpectedRequest
def test_transport():
    transport=ContractTransport([ExpectedRequest("GET","/status",response_json={"ok":True})])
    with httpx.Client(transport=transport) as client:
        with pytest.raises(AssertionError):client.get("https://example.org/wrong")
        assert client.get("https://example.org/status").json()=={"ok":True}
    transport.verify()
