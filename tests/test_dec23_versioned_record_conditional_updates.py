import pytest
from pyweb import support_versioned_record_transitions as r

def test_versioned_record_updates():
    a=r.record_create({"n":1,"x":2})
    detached=r.record_data(a); detached["n"]=8
    assert r.record_data(a)["n"]==1
    assert r.record_update_if(a,0,lambda d:False,lambda d:None) is None
    b=r.record_update_if(a,0,lambda d:True,lambda d:{"n":2})
    assert b=={"version":1,"data":{"n":2}}
    assert r.record_merge_patch(a,0,{"x":None})["data"]=={"n":1}
    assert r.record_update_path(a,0,"n",3)["data"]["n"]==3
    assert r.record_remove_path(a,0,"x")["data"]=={"n":1}
    assert r.record_replace_if_changed(a,0,r.record_data(a))==a
    assert r.record_require_successor(a,b)==b
    assert r.record_history([a,b])==(a,b)
    assert r.record_at_version([a,b],1)==b
    assert r.record_replay(a,0,[lambda d:d["n"],lambda d:d+4])=={"version":2,"data":5}
    with pytest.raises(ValueError): r.record_history([a,a])
    with pytest.raises(ValueError): r.record_update_path(a,1,"n",5)
    with pytest.raises(KeyError): r.record_at_version([a,b],9)
