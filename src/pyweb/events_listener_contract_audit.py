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

    def event_names(self):
        return tuple(sorted(self.required))

    def required_for(self,name):
        return tuple(sorted(self.required[name]))

    def registered_for(self,name):
        return tuple(sorted(i for n,i in self.registered if n==name))

    def missing_for(self,name):
        return tuple(sorted(self.required[name]-set(self.registered_for(name))))

    def is_registered(self,name,identity):
        return (name,identity) in self.registered

    def event_ready(self,name):
        return not self.missing_for(name)

    def require_event(self,name):
        if not self.event_ready(name):raise RuntimeError("Missing event listeners")
        return True

    def coverage(self):
        total=sum(len(ids) for ids in self.required.values())
        return {"required":total,"registered":len(self.registered),"missing":len(self.missing())}

    def report(self):
        return {name:{"required":self.required_for(name),"registered":self.registered_for(name),"missing":self.missing_for(name)} for name in self.event_names()}

    def listen_many(self,name,callbacks):
        if not isinstance(callbacks,dict) or len(callbacks)>100 or any(name not in self.required or identity not in self.required[name] or not callable(cb) or self.is_registered(name,identity) for identity,cb in callbacks.items()):raise ValueError("Invalid listener batch")
        for identity,cb in callbacks.items():self.listen(name,identity,cb)
        return len(callbacks)

    def required_pairs(self):
        return tuple((n,i) for n in self.event_names() for i in self.required_for(n))

    def registered_pairs(self):
        return tuple(sorted(self.registered))

    def ready_events(self):
        return tuple(n for n in self.event_names() if self.event_ready(n))

    def pending_events(self):
        return tuple(n for n in self.event_names() if not self.event_ready(n))

    def listener_callback(self,name,identity):
        return self.registered[(name,identity)]

    def listener_coverage(self,name):
        return {"required":len(self.required_for(name)),"registered":len(self.registered_for(name)),"missing":len(self.missing_for(name))}

    def require_events(self,names):
        names=tuple(names)
        for name in names: self.require_event(name)
        return names

    def contract_changes(self,other):
        if not isinstance(other,EventContracts): raise TypeError("Expected contracts")
        a,b=set(self.required_pairs()),set(other.required_pairs())
        return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

    def listen_contracts(self,callbacks):
        if not isinstance(callbacks,dict) or len(callbacks)>100 or any(not isinstance(k,tuple) or len(k)!=2 or k[0] not in self.required or k[1] not in self.required[k[0]] or k in self.registered or not callable(v) for k,v in callbacks.items()): raise ValueError("Invalid callback inventory")
        for (name,identity),cb in callbacks.items(): self.listen(name,identity,cb)
        return len(callbacks)

    def deployment_report(self):
        return {"ready":not self.missing(),"pending_events":self.pending_events(),"coverage":self.coverage(),"events":self.report()}
