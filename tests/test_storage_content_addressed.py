import pytest
from pyweb.storage_content_addressed import ContentStore

def test_store():
    files={}
    store=ContentStore(lambda p,b:files.update({p:b}),files.__getitem__)
    identity=store.put(b"abc")
    assert store.put(b"abc")==identity
    assert store.get(identity)==b"abc"
    files[store.path(identity)]=b"changed"
    with pytest.raises(ValueError):store.get(identity)
    with pytest.raises(ValueError):store.get("../secret")
