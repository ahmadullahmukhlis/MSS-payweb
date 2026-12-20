import re
def encoding_tokens(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid encoding")
    if not value.strip():
        return ()
    tokens=tuple(x.strip().lower() for x in value.split(","))
    if any(not re.fullmatch(r"[a-z0-9_-]+",x) for x in tokens):
        raise ValueError("Invalid token")
    return tokens
def encoding_header(value):
    return ", ".join(encoding_tokens(value))
def decoding_order(value):
    return tuple(reversed(encoding_tokens(value)))
def encoding_supported(value,supported):
    return all(x in supported for x in encoding_tokens(value))
def unsupported_encodings(value,supported):
    return tuple(dict.fromkeys(x for x in encoding_tokens(value) if x not in supported))
