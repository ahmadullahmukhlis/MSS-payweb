from types import MappingProxyType
TRANSITIONS=MappingProxyType({
    "pending":frozenset({"running","cancelled"}),
    "running":frozenset({"succeeded","failed","pending"}),
    "failed":frozenset({"pending","cancelled"}),
    "succeeded":frozenset(),
    "cancelled":frozenset(),
})
def can_transition(current,target):
    if current not in TRANSITIONS or target not in TRANSITIONS: raise ValueError("Unknown state")
    return target in TRANSITIONS[current]
def transition(current,target):
    if not can_transition(current,target): raise ValueError("Invalid transition")
    return target


def allowed_transitions(current):
    if current not in TRANSITIONS:raise ValueError("Unknown state")
    return TRANSITIONS[current]

def is_terminal(current):
    return not allowed_transitions(current)

def states():
    return tuple(TRANSITIONS)

def terminal_states():
    return tuple(s for s in TRANSITIONS if is_terminal(s))

def predecessors(target):
    if target not in TRANSITIONS: raise ValueError('Unknown state')
    return tuple(s for s,targets in TRANSITIONS.items() if target in targets)

def transition_path(current,targets):
    if current not in TRANSITIONS or not isinstance(targets,(tuple,list)) or len(targets)>1000: raise ValueError('Invalid state path')
    for target in targets: current=transition(current,target)
    return current

def valid_history(history):
    if not isinstance(history,(tuple,list)) or not 1<=len(history)<=1000 or any(s not in TRANSITIONS for s in history): return False
    return all(can_transition(a,b) for a,b in zip(history,history[1:]))

def reachable_states(current):
    if current not in TRANSITIONS: raise ValueError('Unknown state')
    seen={current};pending=[current]
    while pending:
        for state in TRANSITIONS[pending.pop()]:
            if state not in seen: seen.add(state);pending.append(state)
    return tuple(s for s in TRANSITIONS if s in seen and s!=current)

def shortest_path(current,target):
    from collections import deque
    if current not in TRANSITIONS or target not in TRANSITIONS: raise ValueError('Unknown state')
    pending=deque([(current,)]);seen={current}
    while pending:
        path=pending.popleft()
        if path[-1]==target: return path
        for state in sorted(TRANSITIONS[path[-1]]):
            if state not in seen: seen.add(state);pending.append((*path,state))
    return None

def require_terminal(current):
    if not is_terminal(current): raise ValueError('Expected terminal state')
    return current

def transition_counts(history):
    from collections import Counter
    if not valid_history(history): raise ValueError('Invalid state history')
    return dict(Counter(zip(history,history[1:])))

def transition_report(history):
    if not valid_history(history): raise ValueError('Invalid state history')
    return {'initial':history[0],'current':history[-1],'transitions':len(history)-1,'terminal':is_terminal(history[-1])}

def timed_state_history(rows):
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=1000 or any(not isinstance(v,dict) or set(v)!={'state','at'} or type(v['at']) is not int or v['at']<0 for v in rows):raise ValueError('Invalid history')
    if not valid_history([v['state'] for v in rows]) or any(a['at']>b['at'] for a,b in zip(rows,rows[1:])):raise ValueError('Invalid sequence')
    return tuple(dict(v) for v in rows)

def timed_state_append(rows,state,at):
    return timed_state_history((*timed_state_history(rows),{'state':state,'at':at}))

def timed_state_durations(rows,now):
    rows=timed_state_history(rows)
    if type(now) is not int or now<rows[-1]['at']:raise ValueError('Invalid clock')
    result={}
    for a,b in zip(rows,(*rows[1:],{'at':now})):result[a['state']]=result.get(a['state'],0)+b['at']-a['at']
    return result

def timed_state_attempts(rows):
    return sum(v['state']=='running' for v in timed_state_history(rows))

def timed_state_require_attempts(rows,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid maximum')
    n=timed_state_attempts(rows)
    if n>maximum:raise RuntimeError('Attempt budget exceeded')
    return n

def timed_state_report(rows,now):
    rows=timed_state_history(rows)
    return {**transition_report([v['state'] for v in rows]),'durations':timed_state_durations(rows,now),'attempts':timed_state_attempts(rows)}

def timed_state_require_duration(rows,now,limits):
    if not isinstance(limits,dict) or not set(limits)<=TRANSITIONS.keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid limits')
    durations=timed_state_durations(rows,now)
    if any(durations.get(k,0)>v for k,v in limits.items()):raise RuntimeError('State duration exceeded')
    return durations

def timed_state_extension(previous,current):
    a,b=map(timed_state_history,(previous,current))
    if b[:len(a)]!=a:raise ValueError('History changed')
    return b[len(a):]

def timed_state_digest(rows):
    import hashlib,json
    return hashlib.sha256(json.dumps(timed_state_history(rows),sort_keys=True).encode()).hexdigest()

def timed_state_verify(rows,digest):
    import hmac
    rows=timed_state_history(rows)
    if not isinstance(digest,str) or not hmac.compare_digest(timed_state_digest(rows),digest):raise ValueError('History mismatch')
    return rows


def timed_attempt_report(rows,now):
    """Return each running interval separately, including an in-progress attempt."""
    rows=timed_state_history(rows)
    if type(now) is not int or now<rows[-1]["at"]:raise ValueError("Invalid clock")
    attempts=[]
    for index,row in enumerate(rows):
        if row["state"]!="running":continue
        next_row=rows[index+1] if index+1<len(rows) else None
        end=next_row["at"] if next_row else now
        attempts.append({"attempt":len(attempts)+1,"started":row["at"],
                         "ended":end if next_row else None,"seconds":end-row["at"],
                         "outcome":next_row["state"] if next_row else "running"})
    return {"attempts":tuple(attempts),"running_seconds":sum(v["seconds"] for v in attempts),
            "pending_seconds":timed_state_durations(rows,now).get("pending",0),
            "current_state":rows[-1]["state"]}
