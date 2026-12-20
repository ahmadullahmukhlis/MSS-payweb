import re

def parse_length(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,19}",value):
        raise ValueError("Invalid length")
    n=int(value)
    if n>=2**63:
        raise ValueError("Length overflow")
    return n

def canonical_length(value):
    return str(parse_length(value))

def resolve_lengths(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=32:
        raise ValueError("Invalid headers")
    parsed=[parse_length(v) for v in values]
    if len(set(parsed))!=1:
        raise ValueError("Conflicting lengths")
    return parsed[0]

def length_matches(value,data):
    if type(data) is not bytes:
        raise ValueError("Expected bytes")
    return parse_length(value)==len(data)

def enforce_length_budget(value,budget):
    if type(budget) is not int or budget<0:
        raise ValueError("Invalid budget")
    n=parse_length(value)
    if n>budget:
        raise ValueError("Budget exceeded")
    return n
