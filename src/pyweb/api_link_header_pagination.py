from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode

def pagination_links(url,page,per_page,total):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=100 or total<0:raise ValueError("Invalid pagination")
    parts=urlsplit(url)
    if parts.scheme not in ("https","http") or not parts.hostname or parts.username is not None or parts.password is not None or parts.fragment or any(ord(c)<32 or c in '<>"' for c in url):raise ValueError("Invalid trusted URL")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page outside range")
    query=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k not in ("page","per_page")]
    def link(number,rel):
        target=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query+[("page",number),("per_page",per_page)]),""))
        return f'<{target}>; rel="{rel}"'
    links=[link(1,"first"),link(last,"last")]
    if page>1:links.append(link(page-1,"prev"))
    if page<last:links.append(link(page+1,"next"))
    return ", ".join(links)
