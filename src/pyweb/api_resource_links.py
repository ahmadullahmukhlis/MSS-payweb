from urllib.parse import urlsplit
from collections.abc import Mapping

def resource_links(links, *, maximum=20, https_only=False):
    if type(https_only) is not bool:raise ValueError('Invalid HTTPS policy')
    if not isinstance(links,Mapping) or type(maximum) is not int or maximum<1 or len(links)>maximum:
        raise ValueError("Invalid links")
    result={}
    for relation,url in links.items():
        if not isinstance(relation,str) or not relation.isidentifier() or not isinstance(url,str) or len(url)>2048:
            raise ValueError("Invalid resource link")
        if any(c.isspace() or ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in url):
            raise ValueError("Invalid link URL")
        parts=urlsplit(url)
        if parts.scheme not in ("https","http") or not parts.hostname or parts.username is not None or parts.password is not None:
            raise ValueError("Expected absolute HTTP URL")
        if https_only and parts.scheme!="https":raise ValueError("HTTPS required")
        if parts.port==0 or parts.netloc.endswith(":"):raise ValueError("Invalid port")
        result[relation]={"href":url}
    return result
