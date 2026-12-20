import hashlib

def jittered_slot(name,slot,window,*,namespace=None):
    if not isinstance(name,str) or not 1<=len(name)<=200 or any(ord(c)<32 or ord(c)==127 for c in name) or type(slot) is not int or not 0<=slot<2**63 or type(window) is not int or not 1<=window<=86400:raise ValueError("Invalid slot")
    if namespace is not None and (not isinstance(namespace,str) or not 1<=len(namespace)<=200 or any(ord(c)<32 or ord(c)==127 for c in namespace)):raise ValueError("Invalid namespace")
    raw=f"{name}:{slot}".encode()
    if namespace is not None:
        scope=namespace.encode()
        raw=bytes([0])+len(scope).to_bytes(4,"big")+scope+raw
    digest=hashlib.sha256(raw).digest()
    result=slot+int.from_bytes(digest[:8],"big")%window
    if result>=2**63:raise OverflowError("Jittered slot exceeds timestamp budget")
    return result

def jitter_offset(name,slot,window):
    return jittered_slot(name,slot,window)-slot

def slot_bounds(slot,window):
    jittered_slot("validation",slot,window)
    if slot+window-1>=2**63:raise OverflowError("Jitter window exceeds timestamp budget")
    return slot,slot+window-1

def slot_plan(names,slot,window):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid task selection")
    slot_bounds(slot,window)
    return {name:jittered_slot(name,slot,window) for name in names}

def ordered_slots(names,slot,window):
    return tuple(sorted(slot_plan(names,slot,window).items(),key=lambda x:(x[1],x[0])))

def collision_groups(names,slot,window):
    groups={}
    for name,instant in ordered_slots(names,slot,window):groups.setdefault(instant,[]).append(name)
    return {k:tuple(v) for k,v in groups.items() if len(v)>1}

def slot_histogram(names,slot,window):
    from collections import Counter
    return dict(sorted(Counter(slot_plan(names,slot,window).values()).items()))

def due_tasks(names,slot,window,now):
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    return tuple(name for name,instant in ordered_slots(names,slot,window) if instant<=now)

def next_due(names,slot,window,now):
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    return next((instant for _,instant in ordered_slots(names,slot,window) if instant>now),None)

def recurring_slots(name,start,period,window,count):
    slot_bounds(start,window)
    if type(period) is not int or period<window or type(count) is not int or not 1<=count<=1000:raise ValueError("Invalid recurrence")
    return tuple(jittered_slot(name,start+i*period,window) for i in range(count))

def jitter_report(names,slot,window):
    plan=slot_plan(names,slot,window)
    counts=slot_histogram(names,slot,window)
    return {"tasks":len(plan),"occupied_slots":len(counts),"collision_slots":sum(v>1 for v in counts.values()),"peak_tasks":max(counts.values(),default=0)}
