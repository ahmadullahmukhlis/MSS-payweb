from contextlib import ExitStack,contextmanager

@contextmanager
def managed_scope(container,resources):
    """Resolve explicitly registered context-manager factories in order."""
    resources=tuple(resources)
    if len(resources)>100 or len(set(resources))!=len(resources):raise ValueError("Invalid resource list")
    with container.scope(),ExitStack() as stack:
        values={}
        for key in resources:
            manager=container.resolve(key)
            values[key]=stack.enter_context(manager)
        yield values
