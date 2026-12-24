import io
import hashlib
import pytest
from pyweb.storage_verified_read_snapshot import verified_batch,authorized_snapshot

class Storage:
    def __init__(self):
        self.opens=[]
        self.data={"a":b"abc","b":b"def","empty":b""}
    def open_read(self,name):
        self.opens.append(name)
        return io.BytesIO(self.data[name])

def digest(value):
    return hashlib.sha256(value).hexdigest()

def test_denial_prevents_any_read():
    storage=Storage()
    with pytest.raises(PermissionError):
        verified_batch(storage,[("a",digest(b"abc")),("b",digest(b"def"))],
                       actor="u",authorize=lambda a,n:n=="a")
    assert not storage.opens

@pytest.mark.parametrize("entry",[("b","invalid"),("a",digest(b"abc")),None,([],digest(b""))])
def test_invalid_inventory_prevents_reads(entry):
    storage=Storage()
    with pytest.raises(ValueError):
        verified_batch(storage,[("a",digest(b"abc")),entry],actor="u",authorize=lambda *a:True)
    assert not storage.opens

def test_order_and_exact_total_budget():
    storage=Storage()
    result=verified_batch(storage,[("b",digest(b"def")),("a",digest(b"abc")),("empty",digest(b""))],
                          actor="u",authorize=lambda *a:True,max_total=6)
    assert list(result.items())==[("b",b"def"),("a",b"abc"),("empty",b"")]
    assert storage.opens==["b","a","empty"]

def test_total_budget_rejects_overflow():
    storage=Storage()
    with pytest.raises(ValueError):
        verified_batch(storage,[("a",digest(b"abc")),("b",digest(b"def"))],
                       actor="u",authorize=lambda *a:True,max_total=5)

def test_async_authorization_not_silently_ignored():
    storage=Storage()
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        authorized_snapshot(storage,"a",digest(b"abc"),actor="u",authorize=authorize)
    assert not storage.opens
