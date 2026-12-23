import json
from types import SimpleNamespace
import pytest
from pyweb.postgres_notification_listener import *

class Conn:
    def __init__(self):
        self.closed=False;self.sql=[];self.autocommit=False
        self.rows=[SimpleNamespace(channel="orders",pid=3,payload=json.dumps({"event":"order","version":1,"payload":{"id":4}}))]
    def execute(self,sql): self.sql.append(sql)
    def notifies(self,**limits):
        assert limits["timeout"]>0
        yield from self.rows[:limits["stop_after"]]
    def close(self): self.closed=True

def test_channels():
    assert listener_channels(["orders"])==("orders",)
    with pytest.raises(ValueError): listener_channels(['bad"'])
def test_limits():
    assert listener_poll_policy(1,2)==(1.0,2)
    with pytest.raises(ValueError): listener_poll_policy(0,2)
def test_notification():
    assert listener_notification(Conn().rows[0],["orders"])["pid"]==3
def test_open():
    c=Conn();l=NotificationListener(lambda:c,["orders"]).open()
    assert c.autocommit and c.sql==['LISTEN "orders"']
    l.close()
def test_close():
    c=Conn();l=NotificationListener(lambda:c,["orders"]).open();l.close();l.close()
    assert c.closed
def test_session():
    c=Conn();l=NotificationListener(lambda:c,["orders"])
    with pytest.raises(RuntimeError):
        with l.session(): raise RuntimeError("example")
    assert c.closed
def test_poll():
    l=NotificationListener(Conn,["orders"])
    with l.session(): assert len(l.poll(maximum=1))==1
def test_events():
    l=NotificationListener(Conn,["orders"])
    with l.session(): assert l.poll_events({"order":"orders"})[0]["payload"]=={"id":4}
def test_dispatch():
    l=NotificationListener(Conn,["orders"])
    with l.session(): assert l.dispatch({"order":"orders"},{("order",1):lambda p:p["id"]})==(4,)
def test_ready():
    l=NotificationListener(Conn,["orders"])
    assert not l.ready()
    with l.session(): assert l.ready()
def test_wrong_route():
    l=NotificationListener(Conn,["orders"])
    with l.session(),pytest.raises(ValueError): l.poll_events({"other":"orders"})
