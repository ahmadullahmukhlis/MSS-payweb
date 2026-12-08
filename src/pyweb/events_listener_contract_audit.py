class EventContracts:
    def __init__(self,bus,requirements):
        self.bus=bus
        self.required={name:frozenset(ids) for name,ids in requirements.items()}
        self.registered={}
    def listen(self,name,identity,callback):
        if name not in self.required or identity not in self.required[name] or not callable(callback):raise ValueError("Unknown listener contract")
        key=(name,identity)
        if key in self.registered:raise ValueError("Duplicate listener")
        self.bus.listen(name,callback)
        self.registered[key]=callback
    def missing(self):
        return sorted((name,identity) for name,ids in self.required.items() for identity in ids if (name,identity) not in self.registered)
    def require_complete(self):
        if self.missing():raise RuntimeError("Missing event listeners")
