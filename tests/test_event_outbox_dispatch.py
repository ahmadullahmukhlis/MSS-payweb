import json
import pytest
from pyweb.event_outbox_dispatch import EventOutbox,OutboxEvent

def test_enqueue():
    class Session:
        def add(self,row): self.row=row
        def flush(self): self.row.id=7
    s=Session()
    assert EventOutbox(None,None).enqueue(s,"order.created",{"id":3})==7
    assert isinstance(s.row,OutboxEvent)
    assert json.loads(s.row.payload)=={"id":3}
    assert s.row.delivered==0

def test_bounds():
    service=EventOutbox(None,None)
    with pytest.raises(ValueError): service.drain(0)
    with pytest.raises(ValueError): service.enqueue(None,"",{})
    with pytest.raises(ValueError): service.enqueue(None,"event",float("nan"))
