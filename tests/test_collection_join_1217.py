import pytest
from pyweb.collections import collect

def test_collection_join_final_separator():
    assert collect(["a","b","c"]).join(", "," and ")=="a, b and c"
    assert collect(["a"]).join(", "," and ")=="a"
    assert collect([]).join(", "," and ")==""
    assert collect([{"name":"a"},{"name":"b"}]).join(", ",key="name")=="a, b"
    with pytest.raises(TypeError):collect([1]).join()
