import pytest
from pyweb import notification_payload_budget as n
S=n.notification_schema(["title"],["body"])
def test_schema(): assert S=={"required":("title",),"optional":("body",)}
def test_validate():
    with pytest.raises(ValueError): n.notification_validate_schema({"title":"x","private":1},S)
def test_report(): assert n.notification_schema_report({"private":1},S)=={"missing":("title",),"unknown":("private",)}
def test_filter(): assert n.notification_filter({"a":1,"b":2},["a"])=={"a":1}
def test_redact(): assert n.notification_redact({"a":1,"b":2},["a"])=={"b":2}
def test_defaults(): assert n.notification_defaults({"a":2},{"a":1,"b":3})=={"a":2,"b":3}
def test_values():
    with pytest.raises(ValueError): n.notification_check_values({"title":1},S,{"title":lambda v:isinstance(v,str)})
def test_migrate():
    raw=n.notification_document({"title":"x"},version=1)
    assert n.notification_open_document(n.notification_migrate(raw,1,2,{1:lambda v:{**v,"body":"y"}}),version=2)=={"title":"x","body":"y"}
def test_batch(): assert n.notification_schema_batch([{"title":"x"}],S)==({"title":"x"},)
def test_dispatch(): assert n.notification_dispatch_checked({"title":"x"},S,lambda v:v["title"])=="x"
