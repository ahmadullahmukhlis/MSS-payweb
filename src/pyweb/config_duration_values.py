import re
def duration_seconds(value):
    if type(value) is int and 0<=value<=31536000: return value
    if not isinstance(value,str): raise ValueError("Invalid duration")
    m=re.fullmatch(r"([0-9]{1,8})(s|m|h|d)",value)
    if not m: raise ValueError("Invalid duration")
    result=int(m[1])*{"s":1,"m":60,"h":3600,"d":86400}[m[2]]
    if result>31536000: raise ValueError("Duration exceeds limit")
    return result
