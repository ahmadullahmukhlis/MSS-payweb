from dataclasses import dataclass

@dataclass(frozen=True)
class ChannelResult:
    channel:str
    status:str
    def __post_init__(self):
        if not isinstance(self.channel,str) or not self.channel or self.status not in ("accepted","failed","deferred","skipped"):
            raise ValueError("Invalid channel result")

def delivery_summary(results):
    counts=dict.fromkeys(("accepted","failed","deferred","skipped"),0)
    for result in results:
        if not isinstance(result,ChannelResult): raise TypeError("Expected ChannelResult")
        counts[result.status]+=1
    return {"total":sum(counts.values()),**counts}


def channel_delivery_summary(results):
    """Aggregate delivery outcomes per channel in first-seen order."""
    from itertools import islice
    rows=tuple(islice(results,10001))
    if len(rows)>10000:raise ValueError("Too many delivery results")
    groups={}
    for result in rows:
        if not isinstance(result,ChannelResult):raise TypeError("Expected ChannelResult")
        groups.setdefault(result.channel,[]).append(result)
    return {channel:delivery_summary(group) for channel,group in groups.items()}

def validated_results(results):
    from itertools import islice
    rows=tuple(islice(results,10001))
    if len(rows)>10000 or any(not isinstance(r,ChannelResult) for r in rows): raise ValueError('Invalid result inventory')
    return rows

def select_status(results,status):
    if status not in ('accepted','failed','deferred','skipped'): raise ValueError('Invalid status')
    return tuple(r for r in validated_results(results) if r.status==status)

def select_channel(results,channel):
    if not isinstance(channel,str) or not channel: raise ValueError('Invalid channel')
    return tuple(r for r in validated_results(results) if r.channel==channel)

def retryable_channels(results):
    return tuple(dict.fromkeys(r.channel for r in validated_results(results) if r.status in ('failed','deferred')))

def acceptance_ratio(results):
    s=delivery_summary(validated_results(results))
    return s['accepted']/s['total'] if s['total'] else None

def delivery_complete(results):
    s=delivery_summary(validated_results(results))
    return bool(s['total']) and not (s['failed'] or s['deferred'] or s['skipped'])

def require_channels(results,channels):
    if not isinstance(channels,(tuple,list)) or len(channels)>1000 or any(not isinstance(c,str) or not c for c in channels): raise ValueError('Invalid required channels')
    accepted={r.channel for r in select_status(results,'accepted')}
    if not set(channels)<=accepted: raise RuntimeError('Required channels not accepted')
    return True

def delivery_documents(results):
    return tuple({'channel':r.channel,'status':r.status} for r in validated_results(results))

def parse_delivery_documents(documents):
    if not isinstance(documents,(tuple,list)) or len(documents)>10000 or any(not isinstance(r,dict) or set(r)!={'channel','status'} for r in documents): raise ValueError('Invalid result documents')
    return tuple(ChannelResult(**r) for r in documents)

def delivery_report(results):
    rows=validated_results(results)
    return {'summary':delivery_summary(rows),'channels':channel_delivery_summary(rows),'retryable':retryable_channels(rows),'acceptance_ratio':acceptance_ratio(rows)}

def delivery_index(results):
    rows=validated_results(results)
    result={r.channel:r for r in rows}
    if len(result)!=len(rows): raise ValueError("Duplicate channel result")
    return result

def delivery_pending(results,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000 or any(not isinstance(k,str) or not k for k in channels): raise ValueError("Invalid channels")
    index=delivery_index(results)
    return tuple(k for k in dict.fromkeys(channels) if k not in index)

def delivery_merge_retry(previous,retried):
    a,b=map(delivery_index,(previous,retried))
    if any(k not in a or a[k].status not in ("failed","deferred") for k in b): raise ValueError("Invalid retry")
    return tuple({**a,**b}.values())

def delivery_require_inventory(results,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000 or len(set(channels))!=len(channels): raise ValueError("Invalid channels")
    index=delivery_index(results)
    if set(channels)!=set(index): raise ValueError("Channel inventory mismatch")
    return tuple(index[k] for k in channels)

def delivery_required_report(results,channels):
    rows=delivery_require_inventory(results,channels)
    return {"ready":all(r.status=="accepted" for r in rows) and bool(rows),"unaccepted":tuple(r.channel for r in rows if r.status!="accepted")}

def delivery_failed_channels(results):
    return tuple(dict.fromkeys(r.channel for r in select_status(results,"failed")))

def delivery_deferred_channels(results):
    return tuple(dict.fromkeys(r.channel for r in select_status(results,"deferred")))

def delivery_retry_plan(results,*,allow_deferred=True):
    if type(allow_deferred) is not bool: raise ValueError("Invalid retry policy")
    rows=delivery_index(results)
    return tuple(k for k,v in rows.items() if v.status=="failed" or allow_deferred and v.status=="deferred")

def delivery_retry_report(previous,retried):
    rows=delivery_merge_retry(previous,retried)
    return {"outcomes":rows,"summary":delivery_summary(rows),"retryable":delivery_retry_plan(rows)}

def delivery_require_success_ratio(results,minimum):
    import math
    if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=1: raise ValueError("Invalid minimum")
    ratio=acceptance_ratio(results)
    if ratio is None or ratio<minimum: raise RuntimeError("Delivery acceptance below target")
    return ratio

def delivery_quorum_policy(required,optional,minimum_optional=0):
    if any(not isinstance(v,(tuple,list)) or len(v)>1000 or any(not isinstance(k,str) or not k for k in v) or len(set(v))!=len(v) for v in (required,optional)) or set(required)&set(optional) or type(minimum_optional) is not int or not 0<=minimum_optional<=len(optional):raise ValueError("Invalid quorum")
    if not required and not minimum_optional:raise ValueError("Empty quorum")
    return {"required":tuple(required),"optional":tuple(optional),"minimum_optional":minimum_optional}

def delivery_quorum_report(results,policy):
    policy=delivery_quorum_policy(**policy);index=delivery_index(results)
    if not index.keys()<=set((*policy["required"],*policy["optional"])):raise ValueError("Unexpected channel")
    accepted={k for k,v in index.items() if v.status=="accepted"}
    missing=tuple(k for k in policy["required"] if k not in accepted)
    count=sum(k in accepted for k in policy["optional"])
    return {"ready":not missing and count>=policy["minimum_optional"],"missing_required":missing,"optional_accepted":count,"optional_needed":max(0,policy["minimum_optional"]-count)}

def delivery_quorum_require(results,policy):
    report=delivery_quorum_report(results,policy)
    if not report["ready"]:raise RuntimeError("Delivery quorum incomplete")
    return report

def delivery_quorum_retry(results,policy):
    rows=validated_results(results);report=delivery_quorum_report(rows,policy);index=delivery_index(rows)
    if report["ready"]:return ()
    candidates=(*report["missing_required"],*(policy["optional"] if report["optional_needed"] else ()))
    return tuple(k for k in candidates if k not in index or index[k].status in ("failed","deferred"))

def delivery_quorum_possible(results,policy):
    rows=validated_results(results);report=delivery_quorum_report(rows,policy);index=delivery_index(rows)
    return not any(index.get(k) and index[k].status=="skipped" for k in report["missing_required"]) and report["optional_accepted"]+sum(k not in index or index[k].status in ("failed","deferred") for k in policy["optional"])>=policy["minimum_optional"]

def delivery_quorum_merge(previous,retried,policy):
    rows=delivery_merge_retry(previous,retried)
    return {"results":rows,"quorum":delivery_quorum_report(rows,policy)}

def delivery_quorum_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(delivery_quorum_policy(**policy),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def delivery_quorum_compare(previous,current,policy):
    a,b=(delivery_quorum_report(rows,policy) for rows in (previous,current))
    return {"became_ready":not a["ready"] and b["ready"],"regressed":a["ready"] and not b["ready"],"optional_delta":b["optional_accepted"]-a["optional_accepted"]}

def delivery_quorum_fleet(results,policies):
    if not isinstance(results,dict) or not isinstance(policies,dict) or results.keys()!=policies.keys() or len(results)>1000:raise ValueError("Invalid delivery fleet")
    return {k:delivery_quorum_report(v,policies[k]) for k,v in results.items()}

def delivery_quorum_fleet_require(results,policies):
    report=delivery_quorum_fleet(results,policies)
    if not all(v["ready"] for v in report.values()):raise RuntimeError("Fleet quorum incomplete")
    return report


def recipient_delivery_inventory(recipients):
    if not isinstance(recipients,dict) or len(recipients)>1000 or any(not isinstance(k,str) or not k for k in recipients):raise ValueError('Invalid recipients')
    return {k:tuple(delivery_index(v).values()) for k,v in recipients.items()}

def recipient_delivery_report(recipients):
    return {k:delivery_report(v) for k,v in recipient_delivery_inventory(recipients).items()}

def recipient_delivery_summary(recipients):
    from itertools import chain
    inventory=recipient_delivery_inventory(recipients)
    return {'recipients':len(inventory),'complete':sum(delivery_complete(v) for v in inventory.values()),'outcomes':delivery_summary(chain.from_iterable(inventory.values()))}

def recipient_delivery_retry_plan(recipients,*,maximum=1000,allow_deferred=True):
    if type(maximum) is not int or not 0<=maximum<=10000:raise ValueError('Invalid retry budget')
    plan={k:v for k,r in recipient_delivery_inventory(recipients).items() if (v:=delivery_retry_plan(r,allow_deferred=allow_deferred))}
    if sum(map(len,plan.values()))>maximum:raise ValueError('Retry budget exceeded')
    return plan

def recipient_delivery_merge(previous,retried):
    a,b=map(recipient_delivery_inventory,(previous,retried))
    if not b.keys()<=a.keys():raise ValueError('Unknown recipient')
    return {k:delivery_merge_retry(v,b[k]) if k in b else v for k,v in a.items()}

def recipient_delivery_require_complete(recipients):
    r=recipient_delivery_summary(recipients)
    if r['complete']!=r['recipients']:raise RuntimeError('Recipient delivery incomplete')
    return r

def recipient_delivery_documents(recipients):
    return {k:delivery_documents(v) for k,v in recipient_delivery_inventory(recipients).items()}

def recipient_delivery_restore(documents):
    if not isinstance(documents,dict) or len(documents)>1000:raise ValueError('Invalid documents')
    return recipient_delivery_inventory({k:parse_delivery_documents(v) for k,v in documents.items()})

def recipient_delivery_recovered(previous,retried):
    a=recipient_delivery_inventory(previous);b=recipient_delivery_merge(a,retried)
    return tuple(k for k in a if not delivery_complete(a[k]) and delivery_complete(b[k]))

def recipient_delivery_require_channels(recipients,requirements):
    rows=recipient_delivery_inventory(recipients)
    if not isinstance(requirements,dict) or not requirements.keys()<=rows.keys():raise ValueError('Unknown recipient')
    return {k:require_channels(rows[k],v) for k,v in requirements.items()}

def execute_delivery_retry(previous, sender, *, maximum=100, allow_deferred=True, continue_on_error=False):
    """Execute a bounded retry plan using a synchronous channel sender.

    Exceptions are not classified as confirmed non-delivery; callers must
    provide idempotent senders before retrying ambiguous outcomes.
    """
    from .orm_tools import sync_call
    if not callable(sender) or type(maximum) is not int or not 0 <= maximum <= 1000:
        raise ValueError("Invalid retry execution policy")
    if type(continue_on_error) is not bool:
        raise ValueError("Invalid error policy")
    previous = validated_results(previous)
    plan = delivery_retry_plan(previous, allow_deferred=allow_deferred)
    if len(plan) > maximum:
        raise ValueError("Retry budget exceeded")
    retried, errors = [], {}
    for channel in plan:
        try:
            result = sync_call(sender, channel)
        except Exception as exc:
            if not continue_on_error:
                raise
            errors[channel] = type(exc).__name__
            continue
        if not isinstance(result, ChannelResult) or result.channel != channel:
            raise ValueError("Invalid retry outcome")
        retried.append(result)
    report = delivery_retry_report(previous, retried)
    return {**report, "attempted": plan, "errors": errors}
