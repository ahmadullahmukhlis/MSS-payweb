import re
def allow_header(methods):
    if isinstance(methods,str): raise TypeError("Expected method collection")
    result=set()
    from itertools import islice
    methods = tuple(islice(methods, 129))
    if len(methods) > 128:
        raise ValueError('Method inventory exceeds limit')
    for method in methods:
        if not isinstance(method,str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}",method):
            raise ValueError("Invalid method")
        result.add(method)
    return ", ".join(sorted(result))
