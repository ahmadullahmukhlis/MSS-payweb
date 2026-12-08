import pytest
from pydantic import BaseModel,ValidationError
from pyweb.services import Events
from pyweb.events_handler_type_validation import listen_validated
class Payload(BaseModel):
    item_id:int
def test_listener():
    events=Events()
    calls=[]
    listen_validated(events,"created",Payload,lambda p:calls.append(p.item_id))
    events.dispatch("created",{"item_id":5})
    assert calls==[5]
    with pytest.raises(ValidationError):events.dispatch("created",{"item_id":"bad"})
