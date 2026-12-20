from .container import Container

def binding_inventory(container,*,lifetime=None,initialized=None):
    if not isinstance(container,Container):raise TypeError("Container required")
    if lifetime is not None and lifetime not in ("singleton","scoped","transient","instance"):raise ValueError("Invalid lifetime")
    if initialized is not None and type(initialized) is not bool:raise ValueError("Invalid initialization filter")
    with container._lock:
        rows=[]
        for key in container.keys():
            kind=container.lifetime(key)
            ready=container.resolved(key)
            if (lifetime is None or kind==lifetime) and (initialized is None or ready==initialized):
                rows.append({"key":key,"lifetime":kind,"initialized":ready})
        return rows
