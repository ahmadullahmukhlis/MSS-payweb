from .container import Container
def binding_inventory(container):
    if not isinstance(container,Container):raise TypeError("Container required")
    with container._lock:
        keys=set(container._bindings)|set(container._instances)
        return [{"key":key,"lifetime":container._bindings[key][1] if key in container._bindings else "instance","initialized":key in container._instances} for key in keys]
