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
