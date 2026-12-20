import re
def parse_directives(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid Cache-Control")
    result={}
    if not value.strip():
        return result
    for item in value.split(","):
        name,sep,arg=item.strip().partition("=")
        name=name.lower()
        if not re.fullmatch(r"[a-z0-9_-]+",name) or name in result:
            raise ValueError("Invalid or duplicate directive")
        if sep and not re.fullmatch(r"[a-zA-Z0-9_-]+",arg):
            raise ValueError("Unsupported directive value")
        result[name]=arg if sep else None
    return result

def max_age(value):
    arg=parse_directives(value).get("max-age")
    if arg is None:
        return None
    if not re.fullmatch(r"[0-9]{1,19}",arg):
        raise ValueError("Invalid max-age")
    return int(arg)

def prohibits_storage(value):
    return "no-store" in parse_directives(value)

def requires_validation(value):
    return "no-cache" in parse_directives(value)

def shared_cache_permitted(value):
    directives=parse_directives(value)
    return not ({"private","no-store"}&directives.keys())
