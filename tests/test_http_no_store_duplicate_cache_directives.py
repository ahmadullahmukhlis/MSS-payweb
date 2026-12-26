from starlette.responses import Response
from pyweb.http_no_store_dependency import no_store_compliant,apply_no_store,no_store_audit

def test_duplicate_directives():
    response=Response()
    response.raw_headers.extend([(b"cache-control",b"public"),(b"cache-control",b"private, no-store"),(b"x-accel-expires",b"10")])
    assert no_store_audit(response.headers)["public"]
    assert not no_store_compliant(response.headers)
    apply_no_store(response)
    assert no_store_compliant(response.headers)
    assert "x-accel-expires" not in response.headers
