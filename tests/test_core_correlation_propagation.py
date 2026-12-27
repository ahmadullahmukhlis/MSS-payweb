from starlette.responses import Response
from pyweb.http_correlation_context import *
def test_outbound():
    with correlation_scope("abc"):assert correlation_outbound_headers({"x-request-id":"old"})=={"X-Request-ID":"abc"}
def test_response():
    with correlation_scope("abc"):assert correlation_response(Response()).headers["x-request-id"]=="abc"
def test_log():
    assert correlation_log_fields()=={}
    with correlation_scope("abc"):assert correlation_log_fields()=={"request_id":"abc"}
def test_scope():
    with correlation_scope("abc"):
        with correlation_child_scope():assert require_request_id()=="abc"
def test_callback():
    with correlation_scope("abc"):fn=correlation_callback(require_request_id)
    assert fn()=="abc"
    assert current_request_id() is None
