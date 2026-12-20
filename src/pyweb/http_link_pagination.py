from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def pagination_links(url: str, page: int, last_page: int):
    if type(page) is not int or type(last_page) is not int or not 1<=page<=last_page:
        raise ValueError("Invalid page")
    if not isinstance(url,str) or any(ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in url):
        raise ValueError("Invalid URL")
    parts=urlsplit(url)
    if parts.scheme not in ("http","https") or not parts.hostname or parts.username is not None or parts.password is not None:
        raise ValueError("Absolute HTTP URL required")
    pairs=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k!="page"]
    def link(number,rel):
        target=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(pairs+[("page",number)]),""))
        return f'<{target}>; rel="{rel}"'
    links=[link(1,"first")]
    if page>1: links.append(link(page-1,"prev"))
    if page<last_page: links.append(link(page+1,"next"))
    links.append(link(last_page,"last"))
    return ", ".join(links)
