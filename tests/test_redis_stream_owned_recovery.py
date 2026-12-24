from unittest.mock import Mock
import pytest
from pyweb.redis_stream_consumer import RecoverableRedisStream,stream_id,parse_event

def setup():
    client=Mock()
    client.xautoclaim.return_value=[b"0-0",[(b"1-0",{b"event":b'{"x":1}'})],[b"2-0"]]
    client.eval.return_value=1
    return client,RecoverableRedisStream(client,"events","group","worker")

def test_claim_metadata():
    c,s=setup();page=s.reclaim(minimum_idle_ms=100,count=2)
    assert page.cursor=="0-0" and page.deleted==("2-0",)
    assert page.events[0].payload=={"x":1}
    c.xautoclaim.assert_called_once_with("events","group","worker",min_idle_time=100,start_id="0-0",count=2)

def test_next_cursor_and_legacy_reply():
    c,s=setup();c.xautoclaim.return_value=["3-0",[]]
    assert s.reclaim(cursor="1-0").cursor=="3-0"

def test_validation_before_claim():
    c,s=setup()
    for options in ({"count":True},{"minimum_idle_ms":0},{"cursor":"1"}):
        with pytest.raises(ValueError):s.reclaim(**options)
    c.xautoclaim.assert_not_called()

def test_stream_id_bounds():
    assert stream_id(b"18446744073709551615-0")=="18446744073709551615-0"
    for value in ("01-0","18446744073709551616-0","1-","-1-0"):
        with pytest.raises(ValueError):stream_id(value)

def test_duplicate_response():
    c,s=setup();c.xautoclaim.return_value=["0-0",[(b"1-0",{b"event":b'{}'})],["1-0"]]
    with pytest.raises(ValueError):s.reclaim()

def test_strict_event_json():
    for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}'):
        with pytest.raises(ValueError):parse_event({b"event":raw})

def test_ack_checks_ownership():
    c,s=setup()
    assert s.ack_owned("1-0")
    args=c.eval.call_args.args
    assert "XPENDING" in args[0] and args[1:]==(1,"events","group","worker","1-0")
    c.eval.return_value=0
    assert not s.ack_owned("1-0")

def test_recovery_handler_failure_not_acked():
    c,s=setup()
    with pytest.raises(RuntimeError):s.consume_reclaimed(lambda e:False)
    c.eval.assert_not_called()

def test_recovery_reports_lost_ownership():
    c,s=setup();c.eval.return_value=0
    assert s.consume_reclaimed(lambda e:True)=={"cursor":"0-0","outcomes":(("1-0",False),),"deleted":("2-0",)}

def test_normal_consume_uses_owned_ack():
    c,s=setup()
    c.xreadgroup.return_value=[("events",[("1-0",{"event":"{}"})])]
    assert s.consume(lambda e:True)==(("1-0",True),)
    c.eval.assert_called_once()
    c.xack.assert_not_called()
