"""Check synthetic marker exposure across response bodies and repeated headers."""
from itertools import islice
from .security_response_secret_assertion import assert_no_secrets

def assert_private_responses(responses,markers,*,maximum=100,max_body_bytes=1048576):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_body_bytes) is not int or not 1<=max_body_bytes<=10485760 or isinstance(markers,str):
        raise ValueError("Invalid privacy assertion policy")
    values=list(islice(markers,101))
    if not values or len(values)>100 or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in values):
        raise ValueError("Invalid synthetic markers")
    rows=list(islice(responses,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Response inventory limit exceeded")
    for response in rows:
        body=response.content
        if not isinstance(body,bytes) or len(body)>max_body_bytes:
            raise ValueError("Response body budget exceeded")
        assert_no_secrets(response,values)
        # Multi-value HTTP clients may collapse headers in a mapping view.
        if callable(getattr(response.headers,"multi_items",None)):
            if any(v in value for _,value in response.headers.multi_items() for v in values):
                raise AssertionError("Synthetic secret exposed")
    return len(rows)
