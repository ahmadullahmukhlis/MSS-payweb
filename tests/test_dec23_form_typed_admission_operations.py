from datetime import date
from decimal import Decimal
from uuid import UUID
import pytest
from pyweb.form_urlencoded import FormData

def test_typed_form_groups():
    data=FormData("n=2&flag=true&price=1.25&day=2026-12-23&id=12345678-1234-4234-8234-123456789abc&tag=a&tag=b")
    assert data.require_all("n","flag")=={"n":"2","flag":"true"}
    assert data.require_unique("n","flag") is data
    assert data.optional_integer("missing",7)==7
    assert data.optional_boolean("flag") is True
    assert data.optional_boolean("missing",False) is False
    assert data.integer_range("n",1,3)==2
    assert data.decimal("price")==Decimal("1.25")
    assert data.date("day")==date(2026,12,23)
    assert data.uuid("id")==UUID("12345678-1234-4234-8234-123456789abc")
    assert data.distinct_values("tag")==("a","b")
    assert data.all_or_none("n","flag")=={"n":"2","flag":"true"}
    assert data.all_or_none("a","b")=={}
    with pytest.raises(ValueError): data.require_unique("tag")
    with pytest.raises(ValueError): data.all_or_none("n","missing")
    with pytest.raises(ValueError): data.integer_range("n",3,4)
    with pytest.raises(ValueError): FormData("tag=a&tag=a").distinct_values("tag")
