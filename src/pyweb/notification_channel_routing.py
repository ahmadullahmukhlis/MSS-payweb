from collections.abc import Mapping

def resolve_channels(requested, available, *, disabled=()):
    if isinstance(requested,str) or isinstance(disabled,str) or not isinstance(available,Mapping):
        raise TypeError("Invalid channel configuration")
    excluded=set(disabled)
    result=[]
    for name in requested:
        if not isinstance(name,str) or name not in available or not callable(available[name]):
            raise ValueError("Unknown notification channel")
        if name not in excluded and name not in result:
            result.append(name)
    return tuple(result)
