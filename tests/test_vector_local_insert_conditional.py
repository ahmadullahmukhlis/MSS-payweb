import pytest
from pyweb.ai import VectorIndex

def test_conditional_write():
    index=VectorIndex(2)
    assert index.insert_if_absent("a",[3,4],"original")
    assert not index.insert_if_absent("a",[1,0],"different")
    assert index.local_record("a")["vector"]==pytest.approx([.6,.8])
    assert not index.replace_if_text("a","wrong",[1,0],"new")
    assert not index.replace_if_text("missing","original",[1,0],"new")
    assert index.replace_if_text("a","original",[1,0],"new")
    assert index.local_record("a")["text"]=="new"
    with pytest.raises(ValueError):index.replace_if_text("a","new",[0,0],"bad")
    with pytest.raises(ValueError):index.insert_if_absent(" ",[1,0],"bad")
    with pytest.raises(ValueError):index.insert_if_absent("b",[1,0],"é"*32769)
    assert index.count()==1
