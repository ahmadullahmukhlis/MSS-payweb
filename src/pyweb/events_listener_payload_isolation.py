from copy import deepcopy

def listen_isolated(events,name,listener):
    if not callable(listener):raise TypeError("Listener required")
    def receive(payload):
        return listener(deepcopy(payload))
    events.listen(name,receive)
    return receive
