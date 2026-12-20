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
