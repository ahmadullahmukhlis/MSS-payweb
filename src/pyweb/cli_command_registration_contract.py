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

def command_option_inventory(group,name):
    from click import Context,Option
    with Context(group) as context:
        cmd=group.get_command(context,name)
        if cmd is None:raise LookupError("Unknown command")
        return {p.name:{"flags":tuple(p.opts+p.secondary_opts),"required":p.required,"multiple":p.multiple,"nargs":p.nargs,"type":p.type.name,"is_flag":p.is_flag} for p in cmd.params if isinstance(p,Option)}

def command_option_names(group,name):
    return tuple(sorted(command_option_inventory(group,name)))

def command_require_options(group,name,required):
    missing=set(required)-set(command_option_names(group,name))
    if missing:raise ValueError("Missing options: "+", ".join(sorted(missing)))
    return command_option_inventory(group,name)

def command_flag_map(group,name):
    return {flag:key for key,row in command_option_inventory(group,name).items() for flag in row["flags"]}

def command_required_options(group,name):
    return tuple(sorted(k for k,v in command_option_inventory(group,name).items() if v["required"]))

def command_option_changes(previous,current,name):
    a,b=command_option_inventory(previous,name),command_option_inventory(current,name)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def command_breaking_options(previous,current,name):
    a,b=command_option_inventory(previous,name),command_option_inventory(current,name)
    removed=set(command_flag_map(previous,name))-set(command_flag_map(current,name))
    return {"removed_flags":tuple(sorted(removed)),"new_required":tuple(sorted(k for k,v in b.items() if v["required"] and (k not in a or not a[k]["required"]))),"changed_contracts":tuple(sorted(k for k in a.keys()&b.keys() if any(a[k][f]!=b[k][f] for f in ("multiple","nargs","type","is_flag"))))}

def command_release_compatibility(previous,current):
    changes=registration_changes(previous,current)
    shared=set(public_commands(previous))&set(public_commands(current))
    options={k:command_breaking_options(previous,current,k) for k in sorted(shared)}
    return {"removed":tuple(sorted(set(public_commands(previous))-set(public_commands(current)))),"options":{k:v for k,v in options.items() if any(v.values())},"added":changes["added"]}

def require_cli_compatibility(previous,current):
    report=command_release_compatibility(previous,current)
    if report["removed"] or report["options"]:raise ValueError("Breaking CLI changes")
    return report

def command_contract_snapshot(group):
    return {name:{"metadata":command_metadata(group,name),"options":command_option_inventory(group,name)} for name in public_commands(group)}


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
