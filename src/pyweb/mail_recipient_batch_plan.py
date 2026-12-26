from itertools import islice
from email.headerregistry import Address

def recipient_batches(recipients, *, size=50, maximum=10000, exclude=()):
    if type(size) is not int or type(maximum) is not int or not 1<=size<=1000 or not 1<=maximum<=100000 or isinstance(recipients,(str,bytes)):
        raise ValueError("Invalid recipient limits")
    if isinstance(exclude,(str,bytes)):raise ValueError("Expected exclusion inventory")
    excluded=set()
    for index,value in enumerate(exclude):
        if index>=maximum or not isinstance(value,str) or not value or len(value)>254 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid recipient exclusion")
        address=Address(addr_spec=value)
        if not address.username or not address.domain:raise ValueError("Invalid recipient exclusion")
        excluded.add((address.username,address.domain.lower()))
    seen=set()
    ordered=[]
    for index,value in enumerate(recipients):
        if index>=maximum: raise ValueError("Recipient limit exceeded")
        if not isinstance(value,str) or not value or len(value)>254 or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid recipient")
        address=Address(addr_spec=value)
        if not address.username or not address.domain: raise ValueError("Invalid recipient")
        key=(address.username,address.domain.lower())
        if key not in seen and key not in excluded:
            seen.add(key)
            ordered.append(address.addr_spec)
    iterator=iter(ordered)
    return tuple(tuple(islice(iterator,size)) for _ in range((len(ordered)+size-1)//size))


def recipient_inventory(recipients,*,maximum=10000,exclude=()):
    return tuple(v for group in recipient_batches(recipients,size=1000,maximum=maximum,exclude=exclude) for v in group)


def recipient_domain_counts(recipients,**options):
    from collections import Counter
    return dict(Counter(Address(addr_spec=v).domain.lower() for v in recipient_inventory(recipients,**options)))


def recipient_domain_filter(recipients,domains,**options):
    if not isinstance(domains,(tuple,list,set,frozenset)) or len(domains)>1000 or any(not isinstance(v,str) or not v or '@' in v for v in domains): raise ValueError('Invalid domains')
    allowed={v.lower() for v in domains}
    return tuple(v for v in recipient_inventory(recipients,**options) if Address(addr_spec=v).domain.lower() in allowed)


def recipient_batch_report(recipients,*,size=50,maximum=10000,exclude=()):
    groups=recipient_batches(recipients,size=size,maximum=maximum,exclude=exclude)
    return {'batches':len(groups),'recipients':sum(map(len,groups)),'sizes':tuple(map(len,groups))}


def recipient_domain_batches(recipients,*,size=50,maximum=10000):
    groups={}
    for value in recipient_inventory(recipients,maximum=maximum): groups.setdefault(Address(addr_spec=value).domain.lower(),[]).append(value)
    return {k:recipient_batches(v,size=size,maximum=maximum) for k,v in groups.items()}


def recipient_changes(before,after):
    def keys(rows): return {(Address(addr_spec=v).username,Address(addr_spec=v).domain.lower()):v for v in recipient_inventory(rows)}
    a,b=map(keys,(before,after))
    return {'added':tuple(b[k] for k in b if k not in a),'removed':tuple(a[k] for k in a if k not in b)}


def recipient_intersection(left,right):
    a=recipient_inventory(left);b=recipient_inventory(right);changes=recipient_changes(a,b);removed=set(changes['removed'])
    return tuple(v for v in a if v not in removed)


def recipient_require_nonempty(recipients,**options):
    rows=recipient_inventory(recipients,**options)
    if not rows: raise ValueError('No eligible recipients')
    return rows


def recipient_limit_per_domain(recipients,*,limit,maximum=10000):
    if type(limit) is not int or limit<1: raise ValueError('Invalid domain limit')
    counts={};result=[]
    for v in recipient_inventory(recipients,maximum=maximum):
        domain=Address(addr_spec=v).domain.lower()
        if counts.get(domain,0)<limit: result.append(v);counts[domain]=counts.get(domain,0)+1
    return tuple(result)


def recipient_authorized_batches(recipients,*,authorize,size=50,maximum=10000):
    from .orm_tools import sync_call
    if not callable(authorize): raise TypeError('Expected recipient policy')
    rows=recipient_inventory(recipients,maximum=maximum)
    return recipient_batches((v for v in rows if sync_call(authorize,v) is True),size=size,maximum=maximum)

def recipient_domains(recipients,**options):
    return tuple(recipient_domain_counts(recipients,**options))

def recipient_difference(left,right):
    return recipient_changes(left,right)["removed"]

def recipient_union(left,right,*,maximum=10000):
    from itertools import chain
    if isinstance(left,(str,bytes)) or isinstance(right,(str,bytes)): raise ValueError("Expected recipient inventory")
    return recipient_inventory(chain(left,right),maximum=maximum)

def recipient_excluded_domains(recipients,domains,*,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    excluded=set(recipient_domain_filter(rows,domains,maximum=maximum))
    return tuple(v for v in rows if v not in excluded)

def recipient_require_domains(recipients,domains,*,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    selected=recipient_domain_filter(rows,domains,maximum=maximum)
    if len(rows)!=len(selected): raise ValueError("Recipient domain not admitted")
    return rows

def recipient_batch_index(recipients,*,size=50,maximum=10000):
    return tuple({"batch":i,"recipients":rows} for i,rows in enumerate(recipient_batches(recipients,size=size,maximum=maximum),1))

def recipient_batch_resume(recipients,offset,*,size=50,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    if type(offset) is not int or not 0<=offset<=len(rows): raise ValueError("Invalid recipient offset")
    return recipient_batches(rows[offset:],size=size,maximum=maximum)

def recipient_authorized_plan(recipients,*,authorize,maximum=10000):
    from .orm_tools import sync_call
    if not callable(authorize): raise TypeError("Expected recipient policy")
    allowed,denied=[],[]
    for row in recipient_inventory(recipients,maximum=maximum):
        decision=sync_call(authorize,row)
        if type(decision) is not bool: raise TypeError("Expected boolean authorization")
        (allowed if decision else denied).append(row)
    return {"allowed":tuple(allowed),"denied":tuple(denied)}

def recipient_dispatch_batches(recipients,*,authorize,dispatch,size=50,maximum=10000):
    from .orm_tools import sync_call
    if not callable(dispatch): raise TypeError("Expected dispatcher")
    plan=recipient_authorized_plan(recipients,authorize=authorize,maximum=maximum)
    if plan["denied"]: raise PermissionError("Recipient denied")
    return tuple(sync_call(dispatch,batch) for batch in recipient_batches(plan["allowed"],size=size,maximum=maximum))

def recipient_plan_digest(recipients,*,maximum=10000):
    from .json_serialization import json_digest
    return json_digest(list(recipient_inventory(recipients,maximum=maximum)))

def recipient_checkpoint(recipients,offset=0,*,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    if type(offset) is not int or not 0<=offset<=len(rows): raise ValueError("Invalid offset")
    return {"digest":recipient_plan_digest(rows,maximum=maximum),"offset":offset,"total":len(rows)}

def recipient_validate_checkpoint(recipients,checkpoint,*,maximum=10000):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={"digest","offset","total"} or type(checkpoint["total"]) is not int: raise ValueError("Invalid checkpoint")
    expected=recipient_checkpoint(recipients,checkpoint["offset"],maximum=maximum)
    if checkpoint!=expected: raise ValueError("Recipient inventory changed")
    return expected

def recipient_resume_checkpoint(recipients,checkpoint,*,size=50,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    state=recipient_validate_checkpoint(rows,checkpoint,maximum=maximum)
    return recipient_batch_resume(rows,state["offset"],size=size,maximum=maximum)

def recipient_checkpoint_advance(recipients,checkpoint,count,*,maximum=10000):
    rows=recipient_inventory(recipients,maximum=maximum)
    state=recipient_validate_checkpoint(rows,checkpoint,maximum=maximum)
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    return recipient_checkpoint(rows,state["offset"]+count,maximum=maximum)

def recipient_checkpoint_complete(recipients,checkpoint,*,maximum=10000):
    state=recipient_validate_checkpoint(recipients,checkpoint,maximum=maximum)
    return state["offset"]==state["total"]

def recipient_require_complete(recipients,checkpoint,*,maximum=10000):
    if not recipient_checkpoint_complete(recipients,checkpoint,maximum=maximum): raise ValueError("Recipient plan incomplete")
    return True

def recipient_require_authorized(recipients,authorize,*,maximum=10000):
    plan=recipient_authorized_plan(recipients,authorize=authorize,maximum=maximum)
    if plan["denied"]: raise PermissionError("Recipient denied")
    return plan["allowed"]

def recipient_require_domain_budget(recipients,limit,*,maximum=10000):
    if type(limit) is not int or limit<1: raise ValueError("Invalid limit")
    rows=recipient_inventory(recipients,maximum=maximum)
    if any(n>limit for n in recipient_domain_counts(rows,maximum=maximum).values()): raise ValueError("Domain budget exceeded")
    return rows

def recipient_batch_budget(recipients,*,size=50,batches=100,maximum=10000):
    if type(batches) is not int or batches<0: raise ValueError("Invalid batch budget")
    groups=recipient_batches(recipients,size=size,maximum=maximum)
    if len(groups)>batches: raise ValueError("Batch budget exceeded")
    return groups

def recipient_checkpoint_report(recipients,checkpoint,*,maximum=10000):
    state=recipient_validate_checkpoint(recipients,checkpoint,maximum=maximum)
    return {**state,"remaining":state["total"]-state["offset"],"complete":state["total"]==state["offset"]}


async def recipient_async_dispatch_batches(recipients,*,authorize,dispatch,size=50,
                                           maximum=10000,checkpoint=None,on_checkpoint=None):
    """Authorize every pending recipient before dispatching any batch.

    A checkpoint records successful callback returns, not confirmed email
    delivery. A failed or cancelled dispatch is never automatically retried.
    """
    import inspect
    if not callable(authorize) or not callable(dispatch) or on_checkpoint is not None and not callable(on_checkpoint):
        raise TypeError("Expected asynchronous dispatch policy")
    rows=recipient_inventory(recipients,maximum=maximum)
    state=(recipient_checkpoint(rows,maximum=maximum) if checkpoint is None else
           recipient_validate_checkpoint(rows,checkpoint,maximum=maximum))
    batches=recipient_batch_resume(rows,state["offset"],size=size,maximum=maximum)

    async def invoke(callback,*args):
        result=callback(*args)
        return await result if inspect.isawaitable(result) else result

    for batch in batches:
        for address in batch:
            decision=await invoke(authorize,address)
            if type(decision) is not bool:
                raise TypeError("Expected boolean authorization")
            if not decision:
                raise PermissionError("Recipient denied")

    results=[]
    for batch in batches:
        results.append(await invoke(dispatch,batch))
        state=recipient_checkpoint_advance(rows,state,len(batch),maximum=maximum)
        if on_checkpoint is not None:
            await invoke(on_checkpoint,dict(state))
    return {"results":tuple(results),"checkpoint":dict(state)}


def recipient_dispatch_batches(recipients,*,authorize,dispatch,size=50,maximum=10000,
                               checkpoint=None,on_checkpoint=None):
    """Authorize all pending recipients and checkpoint successful batch callbacks.

    Checkpoints track callback returns, not SMTP delivery guarantees.
    """
    from .orm_tools import sync_call
    if not callable(authorize) or not callable(dispatch) or on_checkpoint is not None and not callable(on_checkpoint):
        raise TypeError("Expected recipient dispatch policy")
    rows=recipient_inventory(recipients,maximum=maximum)
    state=recipient_checkpoint(rows,maximum=maximum) if checkpoint is None else recipient_validate_checkpoint(rows,checkpoint,maximum=maximum)
    batches=recipient_batch_resume(rows,state["offset"],size=size,maximum=maximum)
    for batch in batches:
        for address in batch:
            decision=sync_call(authorize,address)
            if type(decision) is not bool:raise TypeError("Expected boolean authorization")
            if not decision:raise PermissionError("Recipient denied")
    results=[]
    for batch in batches:
        results.append(sync_call(dispatch,batch))
        state=recipient_checkpoint_advance(rows,state,len(batch),maximum=maximum)
        if on_checkpoint is not None:sync_call(on_checkpoint,dict(state))
    return {"results":tuple(results),"checkpoint":dict(state)}
