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


def split_history(messages,*,maximum=256):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid history budget')
    rows=tuple(islice(messages,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError('Invalid history')
    history_window(rows,max_bytes=1048576,max_messages=maximum,maximum=maximum)
    system=dict(rows[0]) if rows[0]['role']=='system' else None
    start=1 if system else 0
    return system,tuple(tuple(dict(v) for v in rows[i:i+2]) for i in range(start,len(rows),2))


def history_turn_count(messages,**limits):
    return len(split_history(messages,**limits)[1])


def history_complete(messages,**limits):
    _,turns=split_history(messages,**limits)
    return len(turns[-1])==2


def latest_turn(messages,**limits):
    return split_history(messages,**limits)[1][-1]


def append_user_turn(messages,content,**limits):
    system,turns=split_history(messages,maximum=limits.get('maximum',256))
    if len(turns[-1])!=2 or not isinstance(content,str) or not content.strip(): raise ValueError('Invalid new user turn')
    return history_window(([system] if system else [])+[r for t in turns for r in t]+[{'role':'user','content':content}],**limits)


def append_assistant_turn(messages,content,**limits):
    system,turns=split_history(messages,maximum=limits.get('maximum',256))
    if len(turns[-1])!=1 or not isinstance(content,str): raise ValueError('No pending user turn')
    return history_window(([system] if system else [])+[r for t in turns for r in t]+[{'role':'assistant','content':content}],**limits)


def replace_system_message(messages,content,**limits):
    _,turns=split_history(messages,maximum=limits.get('maximum',256))
    if content is not None and not isinstance(content,str): raise ValueError('Invalid system message')
    prefix=[] if content is None else [{'role':'system','content':content}]
    return history_window(prefix+[r for t in turns for r in t],**limits)


def history_last_turns(messages,count,**limits):
    if type(count) is not int or not 1<=count<=500: raise ValueError('Invalid turn count')
    system,turns=split_history(messages,maximum=limits.get('maximum',256))
    return history_window(([system] if system else [])+[r for t in turns[-count:] for r in t],**limits)


def history_content_free_report(messages,**limits):
    system,turns=split_history(messages,**limits)
    return {'system':system is not None,'turns':len(turns),'complete':sum(len(t)==2 for t in turns),'pending':len(turns[-1])==1}


def history_for_completion(messages,**limits):
    rows=history_window(messages,**limits)
    if rows[-1]['role']!='user': raise ValueError('Completion requires pending user turn')
    return rows

def history_role_counts(messages,**limits):
    from collections import Counter
    system,turns=split_history(messages,**limits)
    return dict(Counter(r['role'] for r in ([system] if system else [])+[r for t in turns for r in t]))

def history_turn_sizes(messages,**limits):
    return tuple(sum(len(r['content'].encode()) for r in turn) for turn in split_history(messages,**limits)[1])

def history_system_bytes(messages,**limits):
    system,_=split_history(messages,**limits)
    return len(system['content'].encode()) if system else 0

def history_complete_turns(messages,**limits):
    return tuple(t for t in split_history(messages,**limits)[1] if len(t)==2)

def history_pending_message(messages,**limits):
    turn=latest_turn(messages,**limits)
    return dict(turn[0]) if len(turn)==1 else None

def history_total_bytes(messages,**limits):
    system,turns=split_history(messages,**limits)
    return (len(system['content'].encode()) if system else 0)+sum(len(r['content'].encode()) for t in turns for r in t)

def history_require_complete(messages,**limits):
    system,turns=split_history(messages,**limits)
    if len(turns[-1])!=2: raise ValueError('Pending turn')
    return ([system] if system else [])+[r for t in turns for r in t]

def history_drop_pending(messages,**limits):
    system,turns=split_history(messages,**limits)
    if len(turns[-1])==1: turns=turns[:-1]
    return ([system] if system else [])+[r for t in turns for r in t]

def history_budget_capacity(messages,**options):
    report=history_window_report(messages,**options)['report']
    return {'bytes':report['remaining_bytes'],'messages':report['remaining_messages']}

def history_require_no_truncation(messages,**options):
    result=history_window_report(messages,**options)
    if result['report']['dropped_messages']: raise ValueError('History truncated')
    return result['messages']

def history_token_count(message,estimate,*,overhead=0):
    from .orm_tools import sync_call
    if not callable(estimate) or type(overhead) is not int or not 0<=overhead<=10000:raise ValueError("Invalid token estimator")
    count=sync_call(estimate,message["content"])
    if type(count) is not int or not 0<=count<=10**9:raise ValueError("Invalid token estimate")
    return count+overhead

def history_token_inventory(messages,estimate,*,overhead=0,maximum=256):
    system,turns=split_history(messages,maximum=maximum)
    return {"system":history_token_count(system,estimate,overhead=overhead) if system else 0,"turns":tuple(sum(history_token_count(r,estimate,overhead=overhead) for r in t) for t in turns)}

def history_token_window(messages,estimate,*,max_tokens,overhead=0,maximum=256):
    if type(max_tokens) is not int or not 1<=max_tokens<=10**9:raise ValueError("Invalid token budget")
    system,turns=split_history(messages,maximum=maximum)
    counts=history_token_inventory(messages if isinstance(messages,(list,tuple)) else ([system] if system else [])+[r for t in turns for r in t],estimate,overhead=overhead,maximum=maximum)
    used=counts["system"];chosen=[]
    for turn,cost in reversed(tuple(zip(turns,counts["turns"]))):
        if used+cost>max_tokens:
            if not chosen:raise ValueError("Latest turn exceeds token budget")
            break
        chosen.insert(0,turn);used+=cost
    return ([system] if system else [])+[r for turn in chosen for r in turn]

def history_token_report(messages,estimate,**options):
    rows=tuple(islice(messages,options.get("maximum",256)+1))
    selected=history_token_window(rows,estimate,**options)
    inventory=history_token_inventory(selected,estimate,overhead=options.get("overhead",0),maximum=options.get("maximum",256))
    total=inventory["system"]+sum(inventory["turns"])
    return {"messages":selected,"retained_tokens":total,"remaining_tokens":options["max_tokens"]-total,"dropped_messages":len(rows)-len(selected)}

def history_completion_tokens(messages,estimate,*,max_tokens,reserve_output,**options):
    if type(reserve_output) is not int or not 0<=reserve_output<max_tokens:raise ValueError("Invalid output reserve")
    rows=history_token_window(messages,estimate,max_tokens=max_tokens-reserve_output,**options)
    if rows[-1]["role"]!="user":raise ValueError("Pending user turn required")
    return rows

def history_token_require_full(messages,estimate,**options):
    report=history_token_report(messages,estimate,**options)
    if report["dropped_messages"]:raise ValueError("History truncated")
    return report["messages"]

def history_token_turn_sizes(messages,estimate,**options):
    return history_token_inventory(messages,estimate,**options)["turns"]

def history_token_budget_check(messages,estimate,*,max_tokens,**options):
    counts=history_token_inventory(messages,estimate,**options)
    if type(max_tokens) is not int or max_tokens<1:raise ValueError("Invalid budget")
    return counts["system"]+sum(counts["turns"])<=max_tokens

def history_token_append_user(messages,content,estimate,*,max_tokens,**options):
    rows=append_user_turn(messages,content,max_bytes=1048576,max_messages=options.get("maximum",256),maximum=options.get("maximum",256))
    return history_token_window(rows,estimate,max_tokens=max_tokens,**options)

def history_token_service(estimate,*,max_tokens,**options):
    if not callable(estimate):raise TypeError("Expected estimator")
    return lambda messages:history_token_report(messages,estimate,max_tokens=max_tokens,**options)
