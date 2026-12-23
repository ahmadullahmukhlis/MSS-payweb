import httpx
import pytest
from pyweb.reactive_component_response_test_contract import *
def response(html="hello",**headers):
    return httpx.Response(200,json={"html":html},headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",**headers})
def test_payload():
    assert component_payload(response())=={"html":"hello"}
def test_fields():
    assert assert_component_exact_fields(response())=={"html":"hello"}
def test_secure():
    assert assert_component_secure(response()).status_code==200
def test_absence():
    assert assert_component_no_fragments(response(),["secret"])=="hello"
def test_escaped():
    assert_component_escaped(response("&lt;b&gt;"),"<b>")
def test_changed():
    assert assert_component_changed(response("a"),response("b"))=="b"
def test_unchanged():
    assert assert_component_unchanged(response(),response())=="hello"
def test_revision():
    assert assert_component_revision(response(ETag='"rev-1"'),1)=="hello"
def test_error():
    assert assert_component_error(httpx.Response(403,text="Denied",headers={"Cache-Control":"no-store"}),403,forbidden=["token"]).status_code==403
def test_transition():
    assert assert_component_transition(response("old"),response("new"),removed=["old"],added=["new"])=="new"
