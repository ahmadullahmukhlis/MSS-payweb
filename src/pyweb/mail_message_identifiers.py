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

def read_reply_id(message):
    values=message.get_all("In-Reply-To",[])
    if not values:return None
    if len(values)!=1:raise ValueError("Ambiguous parent")
    return canonical_message_id(str(values[0]))


def thread_record(message):
    identifier=read_message_id(message)
    parent=read_reply_id(message)
    references=read_references(message)
    if identifier==parent or identifier in references:
        raise ValueError("Self reference")
    return {"id":identifier,"parent":parent,"references":references}


def thread_index(messages,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    rows=tuple(islice(messages,maximum+1))
    if len(rows)>maximum:raise ValueError("Thread budget exceeded")
    result={}
    for message in rows:
        row=thread_record(message)
        if row["id"] in result:raise ValueError("Duplicate message")
        result[row["id"]]=row
    return result


def thread_ancestors(index,identifier):
    identifier=canonical_message_id(identifier)
    if identifier not in index:raise KeyError(identifier)
    seen={identifier}; result=[]
    parent=index[identifier]["parent"]
    while parent is not None:
        if parent in seen:raise ValueError("Thread cycle")
        seen.add(parent);result.append(parent)
        parent=index[parent]["parent"] if parent in index else None
    return tuple(result)


def thread_validate(index):
    for identifier in index:thread_ancestors(index,identifier)
    return index


def thread_roots(index):
    thread_validate(index)
    return tuple(identifier for identifier,row in index.items() if row["parent"] is None)


def thread_orphans(index):
    thread_validate(index)
    return tuple(identifier for identifier,row in index.items() if row["parent"] is not None and row["parent"] not in index)


def thread_children(index,parent):
    parent=canonical_message_id(parent)
    return tuple(identifier for identifier,row in index.items() if row["parent"]==parent)


def thread_depth(index,identifier):
    return len(thread_ancestors(index,identifier))


def thread_report(messages,*,maximum=1000):
    index=thread_validate(thread_index(messages,maximum=maximum))
    return {"messages":len(index),"roots":thread_roots(index),"orphans":thread_orphans(index),
            "max_depth":max((thread_depth(index,k) for k in index),default=0)}

def thread_require_complete(index):
    thread_validate(index)
    if thread_orphans(index): raise ValueError('Thread parent missing')
    return index

def thread_require_reference_chain(index):
    thread_require_complete(index)
    for identifier,row in index.items():
        if tuple(reversed(thread_ancestors(index,identifier)))!=tuple(row['references']): raise ValueError('Reference chain mismatch')
    return index

def thread_descendants(index,identifier):
    identifier=canonical_message_id(identifier);thread_validate(index)
    if identifier not in index: raise KeyError(identifier)
    return tuple(k for k in index if identifier in thread_ancestors(index,k))

def thread_root_for(index,identifier):
    identifier=canonical_message_id(identifier);thread_require_complete(index);rows=thread_ancestors(index,identifier)
    return rows[-1] if rows else identifier

def thread_group_roots(index):
    thread_require_complete(index);groups={}
    for identifier in index: groups.setdefault(thread_root_for(index,identifier),[]).append(identifier)
    return {k:tuple(v) for k,v in groups.items()}

def thread_require_depth(index,maximum):
    if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError('Invalid depth budget')
    thread_validate(index)
    if any(thread_depth(index,k)>maximum for k in index): raise ValueError('Thread depth exceeded')
    return index

def thread_inventory_changes(before,after):
    a,b=map(thread_validate,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}

def thread_require_append_only(before,after):
    row=thread_inventory_changes(before,after)
    if row['removed'] or row['changed']: raise ValueError('Thread history changed')
    return row

def thread_consistency_report(messages,*,maximum=1000):
    rows=thread_require_reference_chain(thread_index(messages,maximum=maximum));groups=thread_group_roots(rows)
    return {'messages':len(rows),'threads':len(groups),'sizes':tuple(len(v) for v in groups.values())}

def thread_require_domain(index,domains):
    if not isinstance(domains,(tuple,list)) or not 1<=len(domains)<=100 or any(not isinstance(v,str) for v in domains): raise ValueError('Invalid domains')
    thread_validate(index);allowed={message_id_domain('<x@'+v+'>') for v in domains}
    if any(message_id_domain(k) not in allowed for k in index): raise ValueError('Message domain denied')
    return index
