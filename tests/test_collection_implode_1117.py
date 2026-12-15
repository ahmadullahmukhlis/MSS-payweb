import pytest
from pyweb.collections import collect

def test_implode_selected_strings():
    assert collect(["a","b"]).implode(",")=="a,b"
    assert collect([{"name":"a"},{"name":"b"}]).implode(" / ",key="name")=="a / b"
    assert collect([]).implode(",")==""
    with pytest.raises(TypeError):collect([None]).implode(",")
