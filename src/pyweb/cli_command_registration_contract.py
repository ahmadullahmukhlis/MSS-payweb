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

def command_parameter_contract(group,name):
    import click
    ctx=click.Context(group)
    command=group.get_command(ctx,name)
    if command is None:
        raise ValueError("unknown command")
    return tuple({"name":p.name,"kind":"option" if isinstance(p,click.Option) else "argument","required":bool(p.required),"nargs":p.nargs,"type":p.type.name,"flags":tuple(p.opts) if isinstance(p,click.Option) else ()} for p in command.params)

def command_option_flags(group,name):
    return tuple(flag for p in command_parameter_contract(group,name) for flag in p["flags"])

def command_required_parameters(group,name):
    return tuple(p["name"] for p in command_parameter_contract(group,name) if p["required"])

def command_argument_names(group,name):
    return tuple(p["name"] for p in command_parameter_contract(group,name) if p["kind"]=="argument")

def command_parameter_snapshot(group):
    return {name:command_parameter_contract(group,name) for name in command_names(group)}

def command_parameter_changes(before,after):
    return {"added":tuple(sorted(set(after)-set(before))),"removed":tuple(sorted(set(before)-set(after))),"changed":tuple(sorted(k for k in set(before)&set(after) if before[k]!=after[k]))}

def command_flag_coverage(group,requirements):
    return {name:tuple(flag for flag in flags if flag not in command_option_flags(group,name)) for name,flags in requirements.items()}

def require_command_flags(group,requirements):
    missing=command_flag_coverage(group,requirements)
    if any(missing.values()):
        raise ValueError("required command flags missing")
    return missing

def command_contract_digest(group):
    import hashlib,json
    return hashlib.sha256(json.dumps(command_parameter_snapshot(group),sort_keys=True).encode()).hexdigest()

def command_contract_report(group):
    snapshot=command_parameter_snapshot(group)
    return {"commands":len(snapshot),"parameters":sum(map(len,snapshot.values())),"required":sum(p["required"] for params in snapshot.values() for p in params),"digest":command_contract_digest(group)}
