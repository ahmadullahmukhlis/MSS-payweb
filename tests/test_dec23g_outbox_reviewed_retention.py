import pytest
from pyweb.cli_backup_outbox_lifecycle import *
@pytest.fixture
def directory(tmp_path):
    with connection(tmp_path) as db,db:
        db.executemany("INSERT INTO notifications(fingerprint,channel,payload,created,updated,status) VALUES (?,'email','[]',0,0,?)",[("a","pending"),("b","delivered"),("c","cancelled")])
    return tmp_path

def test_selection():
    assert lifecycle_selection([2,1])==(1,2)
    with pytest.raises(ValueError): lifecycle_selection([1,1])
def test_states():
    assert lifecycle_states(["pending"])==("pending",)
def test_inventory(directory):
    assert lifecycle_inventory(directory,[1])[0]["status"]=="pending"
def test_report(directory):
    assert lifecycle_report(directory,[1,2])["states"]["delivered"]==1
def test_review(directory):
    assert len(retention_review(directory,days=1,now=100000)["items"])==2
def test_digest(directory):
    plan=retention_review(directory,days=1,now=100000)
    assert retention_digest(plan["items"],plan["cutoff"])==plan["digest"]
def test_execute(directory):
    plan=retention_review(directory,days=1,now=100000)
    with pytest.raises(PermissionError): retention_execute(directory,plan)
    assert retention_execute(directory,plan,confirmed=True)==2
    assert lifecycle_report(directory,[1])["count"]==1
def test_rollback(directory):
    plan=retention_review(directory,days=1,now=100000)
    with connection(directory) as db,db: db.execute("UPDATE notifications SET updated=5 WHERE id=3")
    with pytest.raises(RuntimeError): retention_execute(directory,plan,confirmed=True)
    assert lifecycle_inventory(directory,[2])[0]["status"]=="delivered"
def test_cancel(directory):
    assert lifecycle_cancel_batch(directory,{1:"pending"},confirmed=True,now=10)==1
    assert lifecycle_inventory(directory,[1])[0]["status"]=="cancelled"
def test_page(directory):
    assert lifecycle_page(directory,limit=1)["next_after"]==1
def test_age(directory):
    assert lifecycle_age_report(directory,now=10)["pending"]["oldest_age"]==10
