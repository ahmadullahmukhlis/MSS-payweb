import re
_TOKEN=r"[!#$%&'*+.^_`|~0-9A-Za-z-]+"
def media_type_parts(value):
    if not isinstance(value,str) or len(value)>512 or not re.fullmatch(_TOKEN+"/"+_TOKEN,value):
        raise ValueError("Expected bare media type")
    return tuple(value.lower().split("/"))
def canonical_media_type(value):
    return "/".join(media_type_parts(value))
def media_top_level(value):
    return media_type_parts(value)[0]
def structured_suffix(value):
    subtype=media_type_parts(value)[1]
    return subtype.rsplit("+",1)[1] if "+" in subtype else None
def is_json_media(value):
    top,subtype=media_type_parts(value)
    return top=="application" and (subtype=="json" or subtype.endswith("+json"))
