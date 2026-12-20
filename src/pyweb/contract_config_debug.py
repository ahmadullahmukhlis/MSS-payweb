def resolve_debug(value, default=False):
    """Resolve an optional textual boolean without truthiness coercion."""
    if type(default) is not bool:
        raise ValueError("Invalid default")
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError("Expected text")
    value = value.strip().lower()
    if value not in ("true", "false", "1", "0"):
        raise ValueError("Invalid boolean")
    return value in ("true", "1")
