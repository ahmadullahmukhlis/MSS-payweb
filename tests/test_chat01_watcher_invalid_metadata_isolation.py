import pytest
from pyweb.watcher_hooks import Buffer

@pytest.mark.parametrize("metadata",[{"kind":[]},{"action":[]},{"outcome":[]},{"duration_ms":float("nan")},{"count":"bad"}])
def test_invalid_metadata(metadata):
    b=Buffer(None,"test",10,100)
    b.add(**{"kind":"query","action":"execute",**metadata})
    assert b.events==[]
