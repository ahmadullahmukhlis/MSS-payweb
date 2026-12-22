from urllib.parse import urlsplit

def unsubscribe_headers(url, *, one_click=False):
    if not isinstance(url,str) or not url or len(url)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in url):
        raise ValueError("Invalid unsubscribe URL")
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.fragment:
        raise ValueError("Expected HTTPS unsubscribe URL")
    result={"List-Unsubscribe":f"<{url}>"}
    if one_click: result["List-Unsubscribe-Post"]="List-Unsubscribe=One-Click"
    return result

def unsubscribe_url(value):
    return unsubscribe_headers(value)["List-Unsubscribe"][1:-1]


def unsubscribe_origin(value):
    p = urlsplit(unsubscribe_url(value))
    return (p.scheme, p.hostname.lower(), p.port or 443)


def unsubscribe_allowed(value, origins):
    origin = unsubscribe_origin(value)
    return any(origin == unsubscribe_origin(item) for item in origins)


def unsubscribe_require_origin(value, origins):
    if not unsubscribe_allowed(value, origins):
        raise ValueError("unsubscribe origin denied")
    return value


def unsubscribe_parse_header(value):
    if not isinstance(value, str) or not value.startswith("<") or not value.endswith(">"):
        raise ValueError("invalid List-Unsubscribe header")
    return unsubscribe_url(value[1:-1])


def unsubscribe_parse_post(value):
    if value is None:
        return False
    if value != "List-Unsubscribe=One-Click":
        raise ValueError("invalid one-click directive")
    return True


def unsubscribe_read_headers(headers):
    folded = {}
    for key, value in headers.items():
        name = key.lower()
        if name in folded:
            raise ValueError("duplicate header")
        folded[name] = value
    url = unsubscribe_parse_header(folded.get("list-unsubscribe"))
    return {"url": url, "one_click": unsubscribe_parse_post(folded.get("list-unsubscribe-post"))}


def unsubscribe_checked_headers(value, origins, *, one_click=False):
    if type(one_click) is not bool:
        raise ValueError("invalid one-click setting")
    return unsubscribe_headers(unsubscribe_require_origin(value, origins), one_click=one_click)


def unsubscribe_replace_headers(headers, value, *, one_click=False):
    if type(one_click) is not bool:
        raise ValueError("invalid one-click setting")
    result = {k:v for k,v in headers.items() if k.lower() not in {"list-unsubscribe", "list-unsubscribe-post"}}
    result.update(unsubscribe_headers(value, one_click=one_click))
    return result


def unsubscribe_require_one_click(headers, origins):
    row = unsubscribe_read_headers(headers)
    if not row["one_click"]:
        raise ValueError("one-click required")
    return unsubscribe_require_origin(row["url"], origins)

def unsubscribe_origin_inventory(origins):
    from itertools import islice
    if isinstance(origins,(str,bytes)): raise ValueError('Expected origins')
    rows=tuple(islice(origins,101))
    if not 1<=len(rows)<=100: raise ValueError('Invalid origins')
    result=[]
    for value in rows:
        p=urlsplit(unsubscribe_url(value))
        if p.path not in ('','/') or p.query or p.port==0: raise ValueError('Expected explicit origin')
        result.append(unsubscribe_origin(value))
    return tuple(dict.fromkeys(result))

def unsubscribe_url_policy(value,origins,*,path_prefix='/'):
    if not isinstance(path_prefix,str) or not path_prefix.startswith('/') or '?' in path_prefix or '#' in path_prefix: raise ValueError('Invalid path prefix')
    p=urlsplit(unsubscribe_url(value))
    if p.port==0 or unsubscribe_origin(value) not in unsubscribe_origin_inventory(origins) or not (p.path==path_prefix or p.path.startswith(path_prefix.rstrip('/')+'/')): raise ValueError('Unsubscribe URL denied')
    return value

def unsubscribe_header_policy(value,origins,*,path_prefix='/',one_click=False):
    if type(one_click) is not bool: raise ValueError('Invalid one-click policy')
    return unsubscribe_headers(unsubscribe_url_policy(value,origins,path_prefix=path_prefix),one_click=one_click)

def unsubscribe_read_pairs(pairs):
    from itertools import islice
    rows=tuple(islice(pairs,101))
    if len(rows)>100: raise ValueError('Header budget exceeded')
    selected={}
    for key,value in rows:
        if not isinstance(key,str) or not isinstance(value,str): raise ValueError('Invalid header')
        name=key.lower()
        if name in ('list-unsubscribe','list-unsubscribe-post'):
            if name in selected: raise ValueError('Duplicate header')
            selected[name]=value
    return unsubscribe_read_headers(selected)

def unsubscribe_require_policy(pairs,origins,*,path_prefix='/',one_click=False):
    if type(one_click) is not bool: raise ValueError('Invalid policy')
    row=unsubscribe_read_pairs(pairs);unsubscribe_url_policy(row['url'],origins,path_prefix=path_prefix)
    if one_click and not row['one_click']: raise ValueError('One-click required')
    return row

def unsubscribe_message_apply(message,value,origins,*,one_click=False,path_prefix='/'):
    rows=unsubscribe_header_policy(value,origins,path_prefix=path_prefix,one_click=one_click)
    for name in ('List-Unsubscribe','List-Unsubscribe-Post'):
        if name in message: del message[name]
    for name,v in rows.items(): message[name]=v
    return message

def unsubscribe_message_require(message,origins,**policy):
    return unsubscribe_require_policy(message.raw_items(),origins,**policy)

def unsubscribe_safe_report(pairs,origins,**policy):
    row=unsubscribe_require_policy(pairs,origins,**policy)
    return {'origin':unsubscribe_origin(row['url']),'one_click':row['one_click']}

def unsubscribe_batch_headers(values,origins,*,one_click=False,path_prefix='/'):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected URLs')
    rows=tuple(islice(values,101));origins=tuple(islice(origins,101))
    if len(rows)>100: raise ValueError('URL budget exceeded')
    unsubscribe_origin_inventory(origins)
    return tuple(unsubscribe_header_policy(v,origins,one_click=one_click,path_prefix=path_prefix) for v in rows)

def unsubscribe_origin_matches(value,origins):
    return unsubscribe_origin(value) in unsubscribe_origin_inventory(origins)
