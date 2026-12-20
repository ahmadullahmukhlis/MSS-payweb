def prefer_return(value):
    if not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid Prefer header")
    result=None
    for item in value.split(","):
        name,sep,arg=item.strip().partition("=")
        if name.strip().lower()!="return": continue
        arg=arg.strip().lower()
        if not sep or arg not in ("minimal","representation") or result is not None:
            raise ValueError("Invalid or duplicate return preference")
        result=arg
    return result
