import pytest
from pyweb import attribute_casts as c

@pytest.mark.parametrize("cast,good,expected,bad",[
    (c.signed_int64,"-1",-1,2**63),
    (c.unsigned_int32,"42",42,-1),
    (c.basis_points,10000,10000,10001),
    (c.slug_value,"order-item","order-item","Order Item"),
    (c.sha256_value,"A"*64,"a"*64,"bad"),
    (c.duration_seconds,"60",60,-1),
    (c.month_value,12,12,13),
    (c.iso_weekday,7,7,0),
    (c.strict_json_scalar,False,False,{}),
])
def test_casts(cast,good,expected,bad):
    assert cast(good)==expected
    with pytest.raises(ValueError):
        cast(bad)

def test_timezone():
    assert c.timezone_value("UTC").key=="UTC"
    with pytest.raises(ValueError):
        c.timezone_value("../invalid")
