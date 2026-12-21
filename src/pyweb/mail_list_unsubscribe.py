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
