from test_account_security_api import client,P,H

def test_conditional_cancel(client):
    path=P+"/actions/cancel-conditional"
    body={"purposes":["reset-password"],"expected":{"reset-password":1},"confirmed":True}
    assert client.post(path,json=body).status_code==403
    assert client.post(path,json={**body,"expected":{"reset-password":0}},headers=H).status_code==409
    assert client.post(path,json={**body,"expected":{"verify-email":1}},headers=H).status_code==422
    assert client.post(path,json=body,headers=H).json()=={"cancelled":1}
    assert client.post(path,json=body,headers=H).status_code==409
    assert client.get(P+"/actions/counts",headers={"X-User":"2"}).json()["reset-password"]["pending"]==1

def test_scoped_prune(client):
    assert client.get(P+"/actions/prune-preview?purpose=verify-email&limit=1").json()=={"purpose":"verify-email","total":2,"selected":1,"more":True}
    body={"purposes":["verify-email"],"confirmed":True,"limit":1}
    assert client.post(P+"/actions/prune-scoped",json=body).status_code==403
    assert client.post(P+"/actions/prune-scoped",json=body,headers=H).json()=={"removed":1,"more":True}
    assert client.post(P+"/actions/prune-scoped",json=body,headers=H).json()=={"removed":1,"more":False}
    assert client.get(P+"/actions/counts").json()["reset-password"]["pending"]==1
