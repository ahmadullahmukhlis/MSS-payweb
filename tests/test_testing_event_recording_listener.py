from pyweb.services import Events
from pyweb.testing_event_recording_listener import EventRecorder

def test_record():
    bus=Events()
    recorder=EventRecorder()
    recorder.attach(bus,"order")
    payload={"id":1}
    bus.dispatch("order",payload)
    payload["id"]=2
    assert recorder.assert_emitted("order")==[{"id":1}]
    recorder.reset()
    recorder.assert_emitted("order",count=0)
