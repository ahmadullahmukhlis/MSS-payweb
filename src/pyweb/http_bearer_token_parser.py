import re

def parse_bearer(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid authorization header")
    match=re.fullmatch(r"(?i:Bearer) +([A-Za-z0-9._~+/\-]+=*)",value)
    if match is None: raise ValueError("Invalid bearer credentials")
    return match.group(1)
