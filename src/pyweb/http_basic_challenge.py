def basic_challenge(realm: str, *, utf8=True):
    if not isinstance(realm,str) or not realm or len(realm)>256 or any(ord(c)<32 or ord(c)>126 for c in realm):
        raise ValueError("Invalid realm")
    escaped=realm.replace("\\","\\\\").replace('"','\\"')
    return 'Basic realm="'+escaped+'"'+(', charset="UTF-8"' if utf8 else '')
