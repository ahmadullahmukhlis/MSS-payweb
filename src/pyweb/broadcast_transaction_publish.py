import json,time
from .distributed import Broadcast

def publish_in_transaction(session,channel,payload,*,clock=time.time,max_bytes=65536):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
    if type(max_bytes) is not int or not 1<=max_bytes<=65536 or not callable(clock):raise ValueError("Invalid broadcast policy")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>max_bytes:raise ValueError("Broadcast exceeds limit")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid broadcast time")
    return Broadcast.create(session,channel=channel,payload=raw,created=int(stamp)).id

def validate_limits(max_events,max_total):
    if type(max_events) is not int or not 1<=max_events<=1000 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch limits")
    return max_events,max_total

def prepare_publication(channel,payload):
    import re
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",channel):raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False)
    size=len(raw.encode())
    if size>65536:raise ValueError("Broadcast exceeds limit")
    return {"channel":channel,"payload":json.loads(raw),"bytes":size}

def prepare_batch(entries,*,max_events=100,max_total=1048576):
    from itertools import islice
    validate_limits(max_events,max_total);rows=[];total=0
    for entry in islice(entries,max_events+1):
        if len(rows)>=max_events:raise ValueError("Too many broadcasts")
        row=prepare_publication(*entry);total+=row["bytes"]
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def batch_summary(rows):
    from collections import Counter
    rows=tuple(rows)
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"channels":dict(Counter(r["channel"] for r in rows))}

def require_transaction(session):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    return session

def publish_checked(session,channel,payload):
    require_transaction(session);row=prepare_publication(channel,payload)
    return publish_in_transaction(session,row["channel"],row["payload"])

def publish_batch(session,entries,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def publish_authorized(session,entries,*,actor,authorize,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,r["channel"]) is not True for r in rows):raise PermissionError("Publication denied")
    return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def batch_report(entries,**limits):
    return batch_summary(prepare_batch(entries,**limits))

def publish_report(session,entries,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    ids=tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)
    return {**batch_summary(rows),"ids":ids}

def validate_channel(channel):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
    return channel

def encode_payload(payload,*,max_bytes=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid byte limit")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>max_bytes:raise ValueError("Broadcast exceeds limit")
    return raw

def prepare_broadcast(channel,payload,*,max_bytes=65536):
    return {"channel":validate_channel(channel),"payload":encode_payload(payload,max_bytes=max_bytes)}

def prepare_encoded_batch(entries,*,max_bytes=65536,max_total=1048576):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid broadcast batch")
    result=[];total=0
    for entry in entries:
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:raise ValueError("Invalid entry")
        row=prepare_broadcast(*entry,max_bytes=max_bytes);total+=len(row["payload"].encode())
        if total>max_total:raise ValueError("Batch exceeds budget")
        result.append(row)
    return tuple(result)

def publish_encoded_checked(session,channel,payload,*,max_bytes=65536):
    require_transaction(session)
    row=prepare_broadcast(channel,payload,max_bytes=max_bytes)
    return Broadcast.create(session,**row,created=int(time.time())).id

def publish_encoded_batch(session,entries,*,max_bytes=65536,max_total=1048576):
    require_transaction(session);rows=prepare_encoded_batch(entries,max_bytes=max_bytes,max_total=max_total);created=int(time.time())
    return tuple(Broadcast.create(session,**row,created=created).id for row in rows)

def encoded_batch_summary(rows):
    from collections import Counter
    return {"count":len(rows),"channels":dict(Counter(r["channel"] for r in rows)),"bytes":sum(len(r["payload"].encode()) for r in rows)}

def publish_encoded_authorized(session,actor,channel,payload,*,authorize,max_bytes=65536):
    validate_channel(channel)
    if actor is None or not callable(authorize) or authorize(actor,channel) is not True:raise PermissionError("Publish denied")
    return publish_encoded_checked(session,channel,payload,max_bytes=max_bytes)

def publish_encoded_report(session,entries,*,max_bytes=65536,max_total=1048576):
    require_transaction(session);rows=prepare_encoded_batch(entries,max_bytes=max_bytes,max_total=max_total);created=int(time.time())
    ids=tuple(Broadcast.create(session,**row,created=created).id for row in rows)
    return {"ids":ids,**encoded_batch_summary(rows)}

def fanout_policy(channels,*,maximum=100,max_total=1048576):
    if not isinstance(channels,dict) or not 1<=len(channels)<=100 or any(not callable(v) for v in channels.values()):raise ValueError("Invalid channel contracts")
    for channel in channels:prepare_publication(channel,None)
    validate_limits(maximum,max_total)
    return {"channels":dict(channels),"maximum":maximum,"max_total":max_total}

def fanout_prepare(entries,policy):
    from .orm_tools import sync_call
    from copy import deepcopy
    policy=fanout_policy(**policy)
    rows=prepare_batch(entries,max_events=policy["maximum"],max_total=policy["max_total"])
    for row in rows:
        validator=policy["channels"].get(row["channel"])
        if validator is None or sync_call(validator,deepcopy(row["payload"])) is not True:raise ValueError("Broadcast contract rejected")
    return rows

def fanout_expand(channels,payload,policy):
    if not isinstance(channels,(tuple,list)) or len(channels)!=len(set(channels)):raise ValueError("Invalid channel selection")
    return fanout_prepare(((channel,payload) for channel in channels),policy)

def fanout_authorize(rows,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,row["channel"],deepcopy(row["payload"])) is not True for row in rows):raise PermissionError("Broadcast denied")
    return rows

def fanout_digest(entries,policy):
    import hashlib
    return hashlib.sha256(json.dumps(fanout_prepare(entries,policy),sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def fanout_report(entries,policy):
    rows=fanout_prepare(entries,policy)
    return {**batch_summary(rows),"digest":fanout_digest([(r["channel"],r["payload"]) for r in rows],policy)}

def fanout_publish(session,entries,policy,*,actor,authorize):
    require_transaction(session);rows=fanout_authorize(fanout_prepare(entries,policy),actor,authorize)
    with session.begin_nested():return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def fanout_confirmed(session,entries,policy,*,actor,authorize,expected):
    import hmac
    rows=fanout_prepare(entries,policy);entries=tuple((r["channel"],r["payload"]) for r in rows)
    if not isinstance(expected,str) or len(expected)!=64 or not hmac.compare_digest(fanout_digest(entries,policy),expected):raise ValueError("Broadcast plan changed")
    return fanout_publish(session,entries,policy,actor=actor,authorize=authorize)

def fanout_transaction(db,entries,policy,*,actor,authorize):
    rows=fanout_prepare(entries,policy)
    with db.transaction() as s:return fanout_publish(s,((r["channel"],r["payload"]) for r in rows),policy,actor=actor,authorize=authorize)

def fanout_channel_limits(entries,policy,limits):
    rows=fanout_prepare(entries,policy)
    if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError("Invalid channel limits")
    counts=batch_summary(rows)["channels"]
    if any(n>limits.get(k,0) for k,n in counts.items()):raise ValueError("Channel budget exceeded")
    return rows

def broadcast_publication_plan(entries,*,maximum=100,max_total=1048576):
    rows=prepare_batch(entries,max_events=maximum,max_total=max_total)
    return tuple({"channel":r["channel"],"payload":r["payload"]} for r in rows)

def broadcast_plan_digest(plan):
    import hashlib
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def broadcast_plan_authorize(plan,*,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["channel"],deepcopy(r["payload"])) is not True for r in plan):raise PermissionError("Broadcast denied")
    return plan

def broadcast_plan_confirm(entries,expected,*,maximum=100,max_total=1048576):
    import hmac
    rows=broadcast_publication_plan(entries,maximum=maximum,max_total=max_total)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(broadcast_plan_digest(rows),expected):raise ValueError("Broadcast plan changed")
    return rows

def broadcast_checkpoint_publish(session,entries,expected,*,actor,authorize,maximum=100,max_total=1048576):
    require_transaction(session)
    rows=broadcast_plan_authorize(broadcast_plan_confirm(entries,expected,maximum=maximum,max_total=max_total),actor=actor,authorize=authorize)
    with session.begin_nested():
        return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def broadcast_checkpoint_transaction(db,entries,expected,*,actor,authorize,**limits):
    with db.transaction() as session:return broadcast_checkpoint_publish(session,entries,expected,actor=actor,authorize=authorize,**limits)

def broadcast_checkpoint_report(plan,ids):
    if not isinstance(ids,(list,tuple)) or len(ids)!=len(plan) or len(set(ids))!=len(ids) or any(type(i) is not int or i<1 for i in ids):raise ValueError("Invalid publication IDs")
    return {"digest":broadcast_plan_digest(plan),"count":len(ids),"publications":tuple({"id":i,"channel":r["channel"]} for i,r in zip(ids,plan))}

def broadcast_plan_channel_counts(plan):
    from collections import Counter
    return dict(Counter(r["channel"] for r in plan))

def broadcast_plan_filter(plan,channels):
    if not isinstance(channels,(list,tuple,set,frozenset)):raise ValueError("Invalid channel filter")
    return tuple(r for r in plan if r["channel"] in channels)

def broadcast_checkpoint_service(db,authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda actor,entries,digest:broadcast_checkpoint_transaction(db,entries,digest,actor=actor,authorize=authorize)


def fanout_group_channels(entries,policy):
    result={}
    for v in fanout_prepare(entries,policy):result.setdefault(v['channel'],[]).append(v['payload'])
    return {k:tuple(v) for k,v in result.items()}

def fanout_channel_bytes(entries,policy):
    result={}
    for v in fanout_prepare(entries,policy):result[v['channel']]=result.get(v['channel'],0)+v['bytes']
    return result

def fanout_require_byte_limits(entries,policy,limits):
    rows=fanout_prepare(entries,policy)
    if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid byte limits')
    totals={}
    for v in rows:totals[v['channel']]=totals.get(v['channel'],0)+v['bytes']
    if any(n>limits.get(k,0) for k,n in totals.items()):raise ValueError('Channel byte budget exceeded')
    return rows

def fanout_select_channels(entries,policy,channels):
    rows=fanout_prepare(entries,policy)
    if not isinstance(channels,(tuple,list)) or len(channels)>100 or len(set(channels))!=len(channels) or any(k not in policy['channels'] for k in channels):raise ValueError('Invalid channel selection')
    return tuple((v['channel'],v['payload']) for v in rows if v['channel'] in channels)

def fanout_chunk_entries(entries,policy,*,batch_size):
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError('Invalid batch size')
    rows=tuple((v['channel'],v['payload']) for v in fanout_prepare(entries,policy))
    return tuple(rows[i:i+batch_size] for i in range(0,len(rows),batch_size))

def fanout_require_nonempty(entries,policy):
    rows=fanout_prepare(entries,policy)
    if not rows:raise ValueError('Empty publication')
    return rows

def fanout_require_distinct(entries,policy):
    rows=fanout_prepare(entries,policy)
    keys=[(v['channel'],json.dumps(v['payload'],sort_keys=True,separators=(',',':'))) for v in rows]
    if len(set(keys))!=len(keys):raise ValueError('Duplicate publication')
    return rows

def fanout_preview_authorized(entries,policy,*,actor,authorize):
    rows=fanout_authorize(fanout_prepare(entries,policy),actor,authorize)
    return {**batch_summary(rows),'digest':fanout_digest([(v['channel'],v['payload']) for v in rows],policy)}

def fanout_publish_budgeted(session,entries,policy,*,actor,authorize,limits):
    rows=fanout_require_byte_limits(entries,policy,limits)
    return fanout_publish(session,((v['channel'],v['payload']) for v in rows),policy,actor=actor,authorize=authorize)

def fanout_remaining_budget(entries,policy):
    rows=fanout_prepare(entries,policy);summary=batch_summary(rows)
    return {'events':policy['maximum']-summary['count'],'bytes':policy['max_total']-summary['bytes']}
