import pytest
from pyweb.session_flash import SessionFlash

def test_flash_encoding_preflight():
    flash=SessionFlash(None)
    for value in ("x"*8191,["x"]*4097,{"x":"😀"*3000},10**5000,float("inf"),float("nan"),"\ud800",{1:"x"}):
        with pytest.raises(ValueError):flash._encode_value(value)
    cycle=[];cycle.append(cycle)
    with pytest.raises(ValueError,match="Cyclic"):flash._encode_value(cycle)
    nested=None
    for _ in range(34):nested=[nested]
    with pytest.raises(ValueError):flash._encode_value(nested)
    assert flash._encode_value("x"*8190)=='"'+("x"*8190)+'"'
    assert flash._decode_value(flash._encode_value({"a":[True,False,None,1,1.5,"😀"]}))=={"a":[True,False,None,1,1.5,"😀"]}
    shared=[1,2]
    assert flash._encode_value([shared,shared])=="[[1,2],[1,2]]"
    with pytest.raises(ValueError):flash._encode_value("\n"*4096)
