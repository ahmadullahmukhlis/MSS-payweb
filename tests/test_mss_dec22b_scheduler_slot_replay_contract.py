from pyweb import scheduler_interval_alignment as m
from datetime import datetime,timezone,timedelta
import pytest
a=datetime(2026,1,1,tzinfo=timezone.utc);d=timedelta(seconds=10)

def test_slot_checkpoint():
    assert m.slot_checkpoint(a,d,2)['index']==2

def test_slot_checkpoint_read():
    assert m.slot_checkpoint_read(m.slot_checkpoint(a,d,2))==(a,d,2)

def test_slot_checkpoint_advance():
    assert m.slot_checkpoint_advance(m.slot_checkpoint(a,d,2),a+3*d)['index']==3

def test_slot_checkpoint_pending():
    assert m.slot_checkpoint_pending(m.slot_checkpoint(a,d,1),a+3*d)==(a+2*d,a+3*d)

def test_slot_checkpoint_lag():
    assert m.slot_checkpoint_lag(m.slot_checkpoint(a,d,1),a+3*d)==2

def test_slot_checkpoint_report():
    assert m.slot_checkpoint_report(m.slot_checkpoint(a,d,1),a+3*d)['lag']==2

def test_slot_checkpoint_require_current():
    assert m.slot_checkpoint_require_current(m.slot_checkpoint(a,d,1),a+d)['index']==1

def test_slot_checkpoint_digest():
    assert len(m.slot_checkpoint_digest(m.slot_checkpoint(a,d,1)))==64

def test_slot_checkpoint_require_digest():
    assert m.slot_checkpoint_require_digest(m.slot_checkpoint(a,d,1),m.slot_checkpoint_digest(m.slot_checkpoint(a,d,1)))['index']==1

def test_slot_checkpoint_replay():
    assert m.slot_checkpoint_replay(m.slot_checkpoint(a,d,1),a+3*d,lambda v:None,lambda v:None)['index']==3
