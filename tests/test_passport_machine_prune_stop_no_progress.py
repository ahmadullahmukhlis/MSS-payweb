from pyweb import passport_machine_admin as admin

def test_cleanup_no_progress(monkeypatch):
    calls=[]
    def prune(*args,**kwargs):
        calls.append(kwargs["now"])
        return {"removed":0,"more":True}
    monkeypatch.setattr(admin,"machine_prune_expired",prune)
    assert admin.machine_prune_batches(None,"owner",["a"],now=100)=={"removed":0,"batches":1,"more":True}
    assert calls==[100]
