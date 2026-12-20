from itertools import islice
from urllib.parse import quote
from base64 import b64encode
from .security_response_secret_assertion import assert_no_secrets

def assert_private_responses(responses,markers,*,maximum=100,max_body_bytes=1048576,max_total_bytes=None,encoded=False):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_body_bytes) is not int or not 1<=max_body_bytes<=10485760 or isinstance(markers,(str,bytes)) or type(encoded) is not bool or (max_total_bytes is not None and (type(max_total_bytes) is not int or not 1<=max_total_bytes<=1073741824)):raise ValueError("Invalid privacy assertion policy")
    values=list(islice(markers,101))
    if not values or len(values)>100 or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in values):raise ValueError("Invalid synthetic markers")
    variants=set(values)
    if encoded:
        for value in values:
            variants.update((quote(value,safe=""),b64encode(value.encode()).decode("ascii")))
    rows=list(islice(responses,maximum+1))
    if len(rows)>maximum:raise ValueError("Response inventory limit exceeded")
    total=0
    for response in rows:
        body=response.content
        if not isinstance(body,bytes) or len(body)>max_body_bytes:raise ValueError("Response body budget exceeded")
        total+=len(body)
        if max_total_bytes is not None and total>max_total_bytes:raise ValueError("Aggregate response budget exceeded")
        assert_no_secrets(response,values)
        if any(v.encode() in body for v in variants):raise AssertionError("Synthetic secret exposed")
        headers=response.headers
        items=headers.multi_items() if callable(getattr(headers,"multi_items",None)) else headers.items()
        if any(v in value for _,value in items for v in variants):raise AssertionError("Synthetic secret exposed")
    return len(rows)
