from contextlib import contextmanager
import httpx
from pyweb.testing_httpx_request_contract import ContractTransport

@contextmanager
def contract_client(expected,*,base_url="https://example.test"):
    """Supply a mock-only HTTP client and check all expectations on normal exit."""
    transport=ContractTransport(expected)
    with httpx.Client(base_url=base_url,transport=transport,trust_env=False) as client:
        yield client
        transport.verify()
