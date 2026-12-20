import re
_TOKEN=re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+\Z")

def normalize_name(name):
    if not isinstance(name,str) or not _TOKEN.fullmatch(name):
        raise ValueError("Invalid header name")
    return name.lower()

def header_values(headers,name):
    name=normalize_name(name)
    result=[]
    for key,value in headers:
        if normalize_name(key)==name:
            if not isinstance(value,str) or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):
                raise ValueError("Invalid header value")
            result.append(value)
    return tuple(result)

def unique_header(headers,name):
    values=header_values(headers,name)
    if len(values)>1:
        raise ValueError("Duplicate header")
    return values[0] if values else None

def without_header(headers,name):
    name=normalize_name(name)
    return tuple((k,v) for k,v in headers if normalize_name(k)!=name)

def replace_header(headers,name,value):
    name=normalize_name(name)
    header_values(((name,value),),name)
    return without_header(headers,name)+((name,value),)
