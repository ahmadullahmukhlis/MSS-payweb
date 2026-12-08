from pydantic import BaseModel

def listen_validated(events,name,schema,listener):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(listener):raise TypeError("Invalid listener")
    def receive(payload):
        return listener(schema.model_validate(payload))
    events.listen(name,receive)
    return receive
