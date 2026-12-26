from test_notification_inbox_api import client

def test_snapshot_and_atomic_unread(client):
    p="/api/account/notifications"
    first=client.get(p+"/snapshot?limit=1").json()
    assert first["counts"]=={"total":2,"read":0,"unread":2}
    assert first["next"]=="a"
    empty=client.get(p+"/snapshot?state=read").json()
    assert empty["counts"]==first["counts"] and empty["data"]==[] and empty["next"] is None
    assert client.post(p+"/read",json={"ids":["a"]}).json()=={"changed":1}
    assert client.post(p+"/unread",json={"ids":["a","b"]}).status_code==409
    page=client.get(p+"/snapshot?state=read").json()
    assert page["counts"]=={"total":2,"read":1,"unread":1}
    assert page["data"][0]["notification_id"]=="a"
    assert client.post(p+"/unread",json={"ids":["a","c"]}).status_code==409
    assert client.post(p+"/unread",json={"ids":["a"]}).json()=={"changed":1}
    assert client.get(p+"/snapshot",headers={"X-User":"3"}).status_code==403
