from pyweb.services import Events
from pyweb.events_listener_payload_isolation import listen_isolated
def test_isolation():
    events=Events()
    seen=[]
    def mutate(payload):payload["items"].append(2)
    listen_isolated(events,"sample",mutate)
    events.listen("sample",lambda p:seen.append(p["items"][:]))
    original={"items":[1]}
    events.dispatch("sample",original)
    assert seen==[[1]]
    assert original=={"items":[1]}
