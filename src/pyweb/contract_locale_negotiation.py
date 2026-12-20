def negotiate_locale(preferences, available, default):
    """Select an available language using exact then base-language matches."""
    if default not in available:
        raise ValueError("Default must be available")
    if not isinstance(preferences, (list, tuple)) or len(preferences)>64:
        raise ValueError("Invalid preferences")
    for value in preferences:
        if not isinstance(value,str):
            raise ValueError("Invalid locale")
        value=value.lower().replace("_","-")
        for candidate in (value,value.split("-")[0]):
            if candidate in available:
                return candidate
    return default
