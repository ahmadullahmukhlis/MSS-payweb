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
