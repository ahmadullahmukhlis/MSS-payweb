import re

def resolve_locale(preferred, available, *, default):
    def normalize(value):
        if not isinstance(value,str) or len(value)>128 or not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8})*",value):
            raise ValueError("Invalid locale")
        return value.replace("_","-").lower()
    if isinstance(available,(str,bytes)): raise TypeError("Expected locale collection")
    choices={}
    from itertools import islice
    values=tuple(islice(available,257))
    if len(values)>256:raise ValueError('Too many locales')
    for value in values:
        key=normalize(value)
        if key in choices: raise ValueError("Duplicate locale")
        choices[key]=value
    fallback=normalize(default)
    if fallback not in choices: raise ValueError("Default unavailable")
    if preferred is None: return choices[fallback]
    key=normalize(preferred)
    while key:
        if key in choices: return choices[key]
        key=key.rpartition("-")[0]
    return choices[fallback]
