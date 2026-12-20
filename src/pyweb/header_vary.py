import re

def merge_vary(existing: str, *names: str) -> str:
    tokens=[v.strip() for v in existing.split(',') if v.strip()]+list(names)
    if any(not isinstance(v,str) or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+",v) for v in tokens): raise ValueError('Invalid header name')
    if '*' in tokens: return '*'
    seen=set(); result=[]
    for token in tokens:
        if token.lower() not in seen:
            seen.add(token.lower()); result.append(token)
    return ', '.join(result)
