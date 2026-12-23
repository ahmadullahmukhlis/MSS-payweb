from pyweb import form_request as f
import pytest

def test_cross_fields():
    d={"a":1,"b":2}
    assert f.form_different_fields("a","b")(d) is None
    assert f.form_at_least_one(["a","z"])(d) is None
    assert f.form_exactly_one(["a","b"])(d)
    assert f.form_all_or_none(["a","z"])(d)
    assert f.form_forbidden_when("a",lambda _:True)(d)
    assert f.form_distinct_fields(["a","b"])(d) is None
    assert f.form_integer_total(["a","b"],3)(d) is None
    assert f.form_allowed_pair("a","b",[(1,2)])(d) is None
    assert f.form_requires_fields("a",["z"])(d)
    assert f.form_strict_order(["a","b"])(d) is None
    with pytest.raises(ValueError): f.form_at_least_one(["a","a"])
    assert f.form_cross_errors(d,{"a":f.form_exactly_one(["a","b"])})
