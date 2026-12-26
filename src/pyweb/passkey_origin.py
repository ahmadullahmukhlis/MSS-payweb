"""Canonical WebAuthn relying-party and origin configuration."""
import re
from urllib.parse import urlsplit

def validate_relying_party(rp_id,origin):
    if not isinstance(rp_id,str) or not 1<=len(rp_id)<=253:
        raise ValueError("Invalid passkey RP ID")
    labels=rp_id.split(".")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in labels):
        raise ValueError("Invalid passkey RP ID")
    if not isinstance(origin,str) or not 1<=len(origin)<=2048 or any(ord(c)<=32 or ord(c)>=127 for c in origin):
        raise ValueError("Invalid passkey origin")
    try:
        url=urlsplit(origin)
        host=url.hostname
        port=url.port
    except ValueError:
        raise ValueError("Invalid passkey origin") from None
    if not host or url.username is not None or url.password is not None or url.path or url.query or url.fragment or "?" in origin or "#" in origin:
        raise ValueError("Origin must contain only scheme, host and optional port")
    if url.scheme!="https" and not (url.scheme=="http" and host=="localhost"):
        raise ValueError("Valid secure origin required")
    if host!=rp_id and not host.endswith("."+rp_id):
        raise ValueError("Origin does not match RP ID")
    if port is not None and not 1<=port<=65535:
        raise ValueError("Invalid origin port")
    if (url.scheme=="https" and port==443) or (url.scheme=="http" and port==80):
        raise ValueError("Omit default origin port")
    canonical=url.scheme+"://"+host+((":"+str(port)) if port is not None else "")
    if origin!=canonical:
        raise ValueError("Use the canonical browser origin")
    return rp_id,origin
