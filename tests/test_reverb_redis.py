import json
from pyweb.reverb_redis import decode_event

def test_only_matching_valid_events_are_delivered():
    key="pyweb:broadcast:5:pyweb:orders"
    event={"id":"a"*32,"payload":{"status":"ready"}}
    message={"type":"message","channel":key.encode(),"data":json.dumps(event)}
    assert decode_event(message,key)==event
    assert decode_event({**message,"channel":"other"},key) is None
    assert decode_event({**message,"data":"x"*65537},key) is None
    assert decode_event({**message,"data":'{"id":"'+("a"*32)+'","payload":NaN}'},key) is None
    assert decode_event({**message,"type":"subscribe"},key) is None
