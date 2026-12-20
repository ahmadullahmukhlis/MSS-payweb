from uuid import UUID

def valid_uuid(value, *, versions=(4,), canonical=True):
    if not isinstance(value,str) or len(value)>64:
        return False
    try: parsed=UUID(value)
    except ValueError: return False
    return parsed.version in versions and (not canonical or str(parsed)==value)
