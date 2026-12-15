from pyweb.services import Events

def test_dispatch_snapshot_and_removal():
    events=Events()
    def first(payload):
        events.forget("event",second)
        return payload
    def second(payload):return payload+1
    events.listen("event",first)
    events.listen("event",second)
    assert events.dispatch("event",1)==[1,2]
    assert events.dispatch("event",1)==[1]
    assert events.forget("event")==1
    assert events.dispatch("event")==[]
