import hashlib

def jittered_slot(name,slot,window):
    if not isinstance(name,str) or not name or type(slot) is not int or slot<0 or type(window) is not int or not 1<=window<=86400:raise ValueError("Invalid slot")
    digest=hashlib.sha256(f"{name}:{slot}".encode()).digest()
    return slot+int.from_bytes(digest[:8],"big")%window

def jitter_offset(name,slot,window):
    return jittered_slot(name,slot,window)-slot

def slot_bounds(slot,window):
    jittered_slot("validation",slot,window)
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
