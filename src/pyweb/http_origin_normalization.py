from urllib.parse import urlsplit
import ipaddress

def normalize_origin(value):
    if not isinstance(value,str) or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid origin")
    p=urlsplit(value)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment:
        raise ValueError("Invalid origin")
    host=p.hostname
    if ":" in host:
        host="["+str(ipaddress.IPv6Address(host))+"]"
    else:
        host=host.encode("idna").decode("ascii").lower()
        if any(not x or len(x)>63 or not x[0].isalnum() or not x[-1].isalnum() or any(not (c.isalnum() or c=="-") for c in x) for x in host.split(".")):
            raise ValueError("Invalid hostname")
    port=p.port
    default=443 if p.scheme=="https" else 80
    return f"{p.scheme}://{host}"+(f":{port}" if port is not None and port!=default else "")
