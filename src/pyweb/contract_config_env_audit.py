import re

def _names(names):
    if not isinstance(names,(tuple,list)) or len(names)>10000 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) for n in names):
        raise ValueError("Invalid variable names")
    return tuple(dict.fromkeys(names))

def missing_variables(required,environment):
    return tuple(n for n in _names(required) if n not in environment)

def blank_variables(required,environment):
    return tuple(n for n in _names(required) if n in environment and isinstance(environment[n],str) and not environment[n].strip())

def present_variables(required,environment):
    return tuple(n for n in _names(required) if n in environment)

def unexpected_variables(allowed,environment):
    return tuple(sorted(set(_names(list(environment)))-set(_names(allowed))))

def environment_complete(required,environment):
    return not missing_variables(required,environment) and not blank_variables(required,environment)
