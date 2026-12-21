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
