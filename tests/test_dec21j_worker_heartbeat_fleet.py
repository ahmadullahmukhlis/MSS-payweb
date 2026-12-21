from datetime import datetime,timedelta,timezone
from pyweb.queue_worker_heartbeat_state import WorkerHeartbeat

from pyweb.queue_worker_heartbeat_state import heartbeat_document, heartbeat_from_document, heartbeat_remaining, heartbeat_inventory, heartbeat_fleet_status, heartbeat_expired, heartbeat_next_expiration, heartbeat_merge, heartbeat_require_alive, heartbeat_fleet_report

def test_heartbeat_document():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_document(h)['ttl_us']==60000000


def test_heartbeat_from_document():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_from_document(heartbeat_document(h))==h


def test_heartbeat_remaining():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_remaining(h,a+s)==timedelta(0)


def test_heartbeat_inventory():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_inventory([h])=={'w':h}


def test_heartbeat_fleet_status():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_fleet_status([h],a)=={'w':True}


def test_heartbeat_expired():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_expired([h],a+s)==('w',)


def test_heartbeat_next_expiration():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_next_expiration([h],a)==a+s


def test_heartbeat_merge():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_merge([h],[h.renew(a+s)])[0].last_seen==a+s


def test_heartbeat_require_alive():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_require_alive([h],a,['w'])==('w',)


def test_heartbeat_fleet_report():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);h=WorkerHeartbeat('w',a,s)
    assert heartbeat_fleet_report([h],a)['workers']==1
