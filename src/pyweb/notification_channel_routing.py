from collections.abc import Mapping

def resolve_channels(requested, available, *, disabled=()):
    if isinstance(requested,(str,bytes)) or isinstance(disabled,(str,bytes)) or not isinstance(available,Mapping):
        raise TypeError("Invalid channel configuration")
    from itertools import islice
    requested=tuple(islice(requested,101))
    disabled=tuple(islice(disabled,101))
    if len(requested)>100 or len(disabled)>100 or any(not isinstance(name,str) for name in disabled):raise ValueError('Invalid channel inventory')
    excluded=set(disabled)
    result=[]
    for name in requested:
        if not isinstance(name,str) or name not in available or not callable(available[name]):
            raise ValueError("Unknown notification channel")
        if name not in excluded and name not in result:
            result.append(name)
    return tuple(result)
