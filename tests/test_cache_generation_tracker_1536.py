import pytest
from pyweb.cache_generation_tracker import GenerationTracker
def test_generations():
    g=GenerationTracker()
    assert g.current("a")==0
    assert g.advance("a")==1
    assert g.advance("a")==2
    assert g.current("b")==0
    assert not g.matches("a",1)
    assert g.matches("a",2)
    with pytest.raises(ValueError): g.advance("")
