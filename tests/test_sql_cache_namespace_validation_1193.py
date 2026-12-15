import pytest
from pyweb.distributed import DatabaseCache

def test_namespace_cannot_alias_another_namespace():
    for namespace in ("", "tenant:child", None, "tenant\n"):
        with pytest.raises(ValueError):DatabaseCache(None,namespace)
    assert DatabaseCache(None,"tenant")._key("child:key")=="tenant:child:key"
