import pytest
from pyweb.orm_composite_identity import CompositeIdentity
def test_identity():
    c=CompositeIdentity(("tenant","id"))
    assert c.key({"tenant":1,"id":2})==(1,2)
    assert c.filters({"tenant":1,"id":2})=={"tenant":1,"id":2}
    with pytest.raises(ValueError): c.key({"id":2})
    with pytest.raises(ValueError): c.key({"tenant":None,"id":2})
    with pytest.raises(ValueError): CompositeIdentity(("id","id"))
