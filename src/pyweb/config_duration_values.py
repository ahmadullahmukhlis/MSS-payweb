import re
def duration_seconds(value):
    if type(value) is int and 0<=value<=31536000: return value
    if not isinstance(value,str): raise ValueError("Invalid duration")
    m=re.fullmatch(r"([0-9]{1,8})(s|m|h|d)",value)
    if not m: raise ValueError("Invalid duration")
    result=int(m[1])*{"s":1,"m":60,"h":3600,"d":86400}[m[2]]
    if result>31536000: raise ValueError("Duration exceeds limit")
    return result


def compound_duration_seconds(value):
    """Parse descending unique units, for example 1d2h30m, with the existing annual cap."""
    if not isinstance(value,str) or not 1<=len(value)<=48:
        raise ValueError("Invalid compound duration")
    if not re.fullmatch(r"(?:[0-9]{1,8}d)?(?:[0-9]{1,8}h)?(?:[0-9]{1,8}m)?(?:[0-9]{1,8}s)?",value):
        raise ValueError("Invalid compound duration")
    total=sum(int(number)*{"d":86400,"h":3600,"m":60,"s":1}[unit] for number,unit in re.findall(r"([0-9]+)([dhms])",value))
    return duration_seconds(total)
