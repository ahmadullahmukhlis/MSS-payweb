def verify_commands(group,required):
    from click import Context
    with Context(group) as context:
        available=set(group.list_commands(context))
        missing=set(required)-available
        if missing:raise ValueError("Missing CLI commands: "+", ".join(sorted(missing)))
        return sorted(available)

def command_names(group):
    from click import Context
    with Context(group) as context:
        return tuple(sorted(group.list_commands(context)))

def command_metadata(group,name):
    from click import Context
    with Context(group) as context:
        cmd=group.get_command(context,name)
        if cmd is None:
            raise LookupError("Unknown command")
        return {"name":name,"hidden":bool(cmd.hidden),"deprecated":bool(cmd.deprecated),"help":cmd.help,"parameters":tuple(p.name for p in cmd.params)}

def public_commands(group):
    return tuple(n for n in command_names(group) if not command_metadata(group,n)["hidden"])

def deprecated_commands(group):
    return tuple(n for n in command_names(group) if command_metadata(group,n)["deprecated"])

def missing_commands(group,required):
    return tuple(sorted(set(required)-set(command_names(group))))

def unexpected_commands(group,allowed):
    return tuple(sorted(set(command_names(group))-set(allowed)))

def undocumented_commands(group):
    return tuple(n for n in public_commands(group) if not command_metadata(group,n)["help"])

def registration_report(group,*,required=(),allowed=None):
    return {"commands":command_names(group),"missing":missing_commands(group,required),"unexpected":() if allowed is None else unexpected_commands(group,allowed),"undocumented":undocumented_commands(group)}

def require_registration_policy(group,*,required=(),allowed=None,documented=False):
    report=registration_report(group,required=required,allowed=allowed)
    if report["missing"] or report["unexpected"] or (documented and report["undocumented"]):
        raise ValueError("CLI registration policy failed")
    return report

def registration_changes(previous,current):
    a,b=set(command_names(previous)),set(command_names(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"changed":tuple(sorted(n for n in a&b if command_metadata(previous,n)!=command_metadata(current,n)))}
