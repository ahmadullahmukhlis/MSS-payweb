from collections import Counter

STATES=("pending","running","failed","completed")

def state_counts(states):
    result=Counter()
    for state in states:
        if state not in STATES:
            raise ValueError("Unknown state")
        result[state]+=1
    return {s:result[s] for s in STATES}

def pending_work(states):
    counts=state_counts(states)
    return counts["pending"]+counts["running"]

def failure_ratio(states):
    counts=state_counts(states)
    done=counts["failed"]+counts["completed"]
    return counts["failed"]/done if done else 0.0

def is_drained(states):
    return pending_work(states)==0

def terminal_count(states):
    counts=state_counts(states)
    return counts["failed"]+counts["completed"]
