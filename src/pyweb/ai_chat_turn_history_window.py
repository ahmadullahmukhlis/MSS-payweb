"""Keep the system instruction and newest complete conversational turns."""
from itertools import islice
def history_window(messages,*,max_bytes=16384,max_messages=32,maximum=256):
    if any(type(v) is not int for v in (max_bytes,max_messages,maximum)) or not 1<=max_bytes<=1048576 or not 1<=max_messages<=maximum<=1000:
        raise ValueError("Invalid chat window")
    rows=list(islice(messages,maximum+1))
    if not rows or len(rows)>maximum: raise ValueError("Invalid chat history")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"role","content"} or row["role"] not in ("system","user","assistant") or not isinstance(row["content"],str):
            raise ValueError("Invalid chat message")
    prefix=[rows[0]] if rows[0]["role"]=="system" else []
    turns=[]
    for row in rows[len(prefix):]:
        if row["role"]=="user":
            if turns and len(turns[-1])!=2: raise ValueError("Incomplete prior turn")
            turns.append([row])
        elif row["role"]=="assistant" and turns and len(turns[-1])==1: turns[-1].append(row)
        else: raise ValueError("Invalid turn order")
    if not turns: raise ValueError("User turn required")
    def size(group): return sum(len(r["content"].encode("utf-8")) for r in group)
    chosen=[]
    used=size(prefix)
    count=len(prefix)
    for turn in reversed(turns):
        if used+size(turn)>max_bytes or count+len(turn)>max_messages:
            if not chosen: raise ValueError("Latest turn exceeds window")
            break
        chosen.insert(0,turn);used+=size(turn);count+=len(turn)
    return [dict(r) for r in prefix+[r for turn in chosen for r in turn]]


def history_window_report(messages,*,max_bytes=16384,max_messages=32,maximum=256):
    """Return selected messages separately from content-free window diagnostics."""
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid chat inventory")
    rows=list(islice(messages,maximum+1))
    selected=history_window(rows,max_bytes=max_bytes,max_messages=max_messages,maximum=maximum)
    def bytes_used(group):
        return sum(len(row["content"].encode("utf-8")) for row in group)
    used=bytes_used(selected)
    original=bytes_used(rows)
    return {"messages":selected,"report":{
        "input_messages":len(rows),"retained_messages":len(selected),
        "dropped_messages":len(rows)-len(selected),"input_bytes":original,
        "retained_bytes":used,"dropped_bytes":original-used,
        "remaining_bytes":max_bytes-used,"remaining_messages":max_messages-len(selected),
        "system_retained":selected[0]["role"]=="system",
        "latest_turn_complete":selected[-1]["role"]=="assistant"}}
