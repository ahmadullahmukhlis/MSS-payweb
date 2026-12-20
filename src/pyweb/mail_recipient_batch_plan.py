from itertools import islice
from email.headerregistry import Address

def recipient_batches(recipients, *, size=50, maximum=10000):
    if type(size) is not int or type(maximum) is not int or not 1<=size<=1000 or not 1<=maximum<=100000 or isinstance(recipients,str):
        raise ValueError("Invalid recipient limits")
    seen=set()
    ordered=[]
    for index,value in enumerate(recipients):
        if index>=maximum: raise ValueError("Recipient limit exceeded")
        if not isinstance(value,str) or not value or len(value)>254 or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid recipient")
        address=Address(addr_spec=value)
        if not address.username or not address.domain: raise ValueError("Invalid recipient")
        key=(address.username,address.domain.lower())
        if key not in seen:
            seen.add(key)
            ordered.append(address.addr_spec)
    iterator=iter(ordered)
    return tuple(tuple(islice(iterator,size)) for _ in range((len(ordered)+size-1)//size))
