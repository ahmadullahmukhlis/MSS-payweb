from pyweb import passport_introspection as api

def test_single_uses_batch_contract(monkeypatch):
    calls=[]
    def batch(service,client,rows,**options):
        calls.append((client,rows,options))
        return ({"active":False},)
    monkeypatch.setattr(api,"introspect_many",batch)
    assert api.introspect(None,"client","invalid")=={"active":False}
    assert calls==[("client",["invalid"],{"maximum":1})]
