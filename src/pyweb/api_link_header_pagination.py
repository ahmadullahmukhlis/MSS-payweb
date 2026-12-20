from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
import re

def pagination_links(url,page,per_page,total,*,page_parameter="page",size_parameter="per_page"):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=100 or not 0<=total<2**63:raise ValueError("Invalid pagination")
    if any(not isinstance(p,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",p) for p in (page_parameter,size_parameter)) or page_parameter==size_parameter:raise ValueError("Invalid pagination parameters")
    if not isinstance(url,str) or len(url)>8192 or any(ord(c)<33 or ord(c)==127 or c in '<>"\\' for c in url):raise ValueError("Invalid trusted URL")
    parts=urlsplit(url)
    if parts.scheme not in ("https","http") or not parts.hostname or parts.username is not None or parts.password is not None or parts.fragment or parts.port==0:raise ValueError("Invalid trusted URL")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page outside range")
    query=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True,max_num_fields=256) if k not in (page_parameter,size_parameter)]
    def link(number,rel):
        target=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query+[(page_parameter,number),(size_parameter,per_page)]),""))
        return f'<{target}>; rel="{rel}"'
    links=[link(1,"first"),link(last,"last")]
    if page>1:links.append(link(page-1,"prev"))
    if page<last:links.append(link(page+1,"next"))
    return ", ".join(links)
