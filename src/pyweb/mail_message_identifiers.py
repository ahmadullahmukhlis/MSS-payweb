import re
from email.utils import make_msgid

def message_id(domain):
    if not isinstance(domain,str) or len(domain)>253 or not domain.isascii():
        raise ValueError("Invalid domain")
    labels=domain.split(".")
    if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",label) for label in labels): raise ValueError("Invalid domain")
    return make_msgid(domain=domain.lower())

def apply_message_id(message,domain):
    if message.get("Message-ID") is not None: raise ValueError("Message-ID already set")
    value=message_id(domain)
    message["Message-ID"]=value
    return value


def ensure_message_id(message,domain):
    existing=message.get_all("Message-ID",[])
    if not existing:return apply_message_id(message,domain)
    if len(existing)!=1:raise ValueError("Multiple message identifiers")
    value=str(existing[0])
    if len(value)>998 or not re.fullmatch(r"<[^<>@\s]+@[^<>@\s]+>",value):raise ValueError("Invalid message identifier")
    return value

def parse_message_id(value):
    if not isinstance(value,str) or len(value)>998 or not value.isascii() or not re.fullmatch(r"<[A-Za-z0-9!#$%&'*+/=?^_\x60{|}~.-]+@[A-Za-z0-9.-]+>",value):
        raise ValueError("Invalid message identifier")
    local,domain=value[1:-1].split("@")
    if local.startswith(".") or local.endswith(".") or ".." in local:
        raise ValueError("Invalid local identifier")
    if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label) for label in domain.split(".")) or len(domain)>253:
        raise ValueError("Invalid identifier domain")
    return local,domain.lower()

def canonical_message_id(value):
    local,domain=parse_message_id(value)
    return f"<{local}@{domain}>"

def message_id_domain(value):
    return parse_message_id(value)[1]

def message_id_matches(left,right):
    return canonical_message_id(left)==canonical_message_id(right)

def reference_ids(value, *, maximum=50):
    if type(maximum) is not int or not 1<=maximum<=100 or not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid references")
    parts=value.split()
    if len(parts)>maximum:
        raise ValueError("Too many references")
    return tuple(dict.fromkeys(canonical_message_id(v) for v in parts))

def references_header(values, *, maximum=50):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100 or isinstance(values,(str,bytes)):
        raise ValueError("Invalid reference inventory")
    values=tuple(islice(values,maximum+1))
    if len(values)>maximum:
        raise ValueError("Too many references")
    raw=" ".join(dict.fromkeys(canonical_message_id(v) for v in values))
    if len(raw)>8192:
        raise ValueError("References exceed budget")
    return raw

def append_reference(value, parent, *, maximum=50):
    rows=reference_ids(value,maximum=maximum)
    return references_header(tuple(dict.fromkeys((*rows,canonical_message_id(parent)))),maximum=maximum)

def read_message_id(message):
    values=message.get_all("Message-ID",[])
    if len(values)!=1:
        raise ValueError("Expected one Message-ID")
    return canonical_message_id(str(values[0]))

def read_references(message, *, maximum=50):
    values=message.get_all("References",[])
    if len(values)>1:
        raise ValueError("Ambiguous references")
    return reference_ids(str(values[0]) if values else "",maximum=maximum)

def apply_reply_headers(message, parent, *, maximum=50):
    identifier=read_message_id(parent)
    references=references_header(tuple(dict.fromkeys((*read_references(parent,maximum=maximum),identifier))),maximum=maximum)
    if message.get_all("In-Reply-To",[]) or message.get_all("References",[]):
        raise ValueError("Reply headers already present")
    message["In-Reply-To"]=identifier
    message["References"]=references
    return message
