from pyweb.collection_keyed_change_set import keyed_merge_conflicts

def row(i,a,b=0):return {"id":i,"a":a,"b":b}

def test_three_way():
    report=keyed_merge_conflicts([row(1,0),row(2,0),row(3,0)],
      [row(1,1),row(3,1),row(4,1)], [row(1,2),row(2,2),row(3,0,1),row(4,2)],
      identity="id",fields=["a","b"])
    assert report["conflicts"]==[
        {"identity":1,"kind":"update_update","fields":("a",)},
        {"identity":2,"kind":"delete_update","fields":("a",)},
        {"identity":4,"kind":"create_create","fields":("a",)}]
    assert not report["compatible"]

def test_matching_edits():
    assert keyed_merge_conflicts([row(1,0)],[row(1,1)],[row(1,1)],identity="id",fields=["a","b"])["compatible"]
