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
