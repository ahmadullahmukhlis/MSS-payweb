from types import SimpleNamespace
from pyweb.advanced import Factory

def test_factory_state_composition_and_override():
    root=Factory(SimpleNamespace,lambda:{"name":"base","active":False})
    derived=root.state({"active":True}).state(lambda row:{"label":row["name"]+"!"})
    assert vars(derived.make())=={"name":"base","active":True,"label":"base!"}
    assert derived.make(active=False).active is False
    assert root.make().active is False
