from itertools import islice
from urllib.parse import quote
from base64 import b64encode

def assert_no_secrets(response,secrets,*,encoded=False):
    if isinstance(secrets,(str,bytes)) or type(encoded) is not bool:raise ValueError("Invalid synthetic secret inventory")
    values=tuple(islice(secrets,101))
    if len(values)>100 or any(not isinstance(s,str) or not 1<=len(s)<=4096 for s in values):raise ValueError("Nonempty synthetic secret required")
    body=response.content
    headers=tuple(response.headers.values())
    for secret in values:
        variants={secret}
        if encoded:
            variants.add(quote(secret,safe=""))
            variants.add(b64encode(secret.encode()).decode("ascii"))
        if any(v.encode() in body or any(v in h for h in headers) for v in variants):raise AssertionError("Synthetic secret exposed")
    return response
