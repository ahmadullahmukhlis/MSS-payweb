def verify_commands(group,required):
    from click import Context
    with Context(group) as context:
        available=set(group.list_commands(context))
        missing=set(required)-available
        if missing:raise ValueError("Missing CLI commands: "+", ".join(sorted(missing)))
        return sorted(available)
