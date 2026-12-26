from pyweb.cache_authenticated_json import EncryptedJsonCache

class Backend:
    def __init__(self):self.rows={}
    def put(self,k,v,ttl):self.rows[k]=v
    def get(self,k):return self.rows.get(k)
    def forget(self,k):self.rows.pop(k,None)

def test_rotation_report():
    backend=Backend()
    keys={"old":b"a"*32,"new":b"b"*32}
    old=EncryptedJsonCache(backend,keys,active="old",namespace="app")
    new=EncryptedJsonCache(backend,keys,active="new",namespace="app")
    old.put("a",1)
    new.put("b",2)
    backend.rows["wrong"]=backend.rows["a"]
    assert new.rotation_report(["a","b","c","wrong"])=={"a":{"state":"rotate","key_id":"old"},"b":{"state":"current","key_id":"new"},"c":{"state":"missing"},"wrong":{"state":"invalid"}}
