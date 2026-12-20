import re
TOKEN=r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+"

def media_type(value):
    if not isinstance(value,str) or len(value)>1024 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid media type")
    head=value.split(";",1)[0].strip()
    if not re.fullmatch(TOKEN+"/"+TOKEN,head) or "*" in head:
        raise ValueError("Invalid media type")
    return head.lower()

def is_json(value):
    kind=media_type(value)
    major,minor=kind.split("/")
    return major=="application" and (minor=="json" or minor.endswith("+json"))
