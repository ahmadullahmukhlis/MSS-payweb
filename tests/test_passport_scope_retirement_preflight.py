import pytest
from pyweb.passport_scope_inventory import scope_retirement_report

def test_retirement():
    rows={"a":{"client_id":"a","active_tokens":2,"scopes":{"read":2,"write":1}},
          "b":{"client_id":"b","active_tokens":1,"scopes":{"write":0}}}
    result=scope_retirement_report(rows,["write","read"])
    assert result["blocked_clients"]==("a",)
    assert result["scope_totals"]=={"write":1,"read":2}
    assert not result["ready"]
    assert scope_retirement_report(rows,["unused"])["ready"]
    with pytest.raises(ValueError):scope_retirement_report({"wrong":rows["a"]},["read"])
