"""Install aliases only for existing commands on a dedicated Click group."""
import re
import click

def install_aliases(group,aliases):
    if not isinstance(group,click.Group) or not isinstance(aliases,dict) or not 1<=len(aliases)<=100:
        raise ValueError("Invalid alias registry")
    original=dict(group.commands)
    for name,target in aliases.items():
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9:-]{0,79}",name) or name in original or not isinstance(target,str) or target not in original:
            raise ValueError("Invalid command alias")
    for name,target in aliases.items():
        group.add_command(original[target],name=name)
    return tuple(sorted(aliases))


def validate_aliases(group,aliases):
    if not isinstance(group,click.Group) or not isinstance(aliases,dict) or not 1<=len(aliases)<=100: raise ValueError('Invalid alias registry')
    original=group.commands
    for name,target in aliases.items():
        if not isinstance(name,str) or not re.fullmatch(r'[a-z][a-z0-9:-]{0,79}',name) or name in original or not isinstance(target,str) or target not in original: raise ValueError('Invalid command alias')
    return dict(aliases)


def alias_plan(group,aliases):
    rows=validate_aliases(group,aliases)
    return tuple({'alias':name,'target':target} for name,target in sorted(rows.items()))


def alias_targets(group):
    by_id={}
    for name,command in group.commands.items(): by_id.setdefault(id(command),[]).append(name)
    return tuple(tuple(sorted(names)) for names in by_id.values() if len(names)>1)


def require_alias(group,alias,target):
    if alias not in group.commands or target not in group.commands or group.commands[alias] is not group.commands[target] or alias==target: raise LookupError('Alias not registered')
    return group.commands[alias]


def remove_alias(group,alias,target):
    require_alias(group,alias,target);del group.commands[alias]
    return alias


def alias_scope(group,aliases):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        rows=validate_aliases(group,aliases);original={name:group.commands[target] for name,target in rows.items()}
        install_aliases(group,rows)
        try: yield group
        finally:
            for name,command in original.items():
                if group.commands.get(name) is command: del group.commands[name]
    return scope()


def aliases_for(group,target):
    if target not in group.commands: raise KeyError(target)
    return tuple(sorted(n for n,c in group.commands.items() if n!=target and c is group.commands[target]))


def alias_registry_report(group,aliases):
    rows=validate_aliases(group,aliases)
    return {'commands':len(group.commands),'aliases':len(rows),'targets':tuple(sorted(set(rows.values()))),'plan':alias_plan(group,rows)}


def alias_changes(previous,current):
    if not isinstance(previous,dict) or not isinstance(current,dict): raise ValueError('Expected alias maps')
    return {'added':tuple(sorted(current.keys()-previous.keys())),'removed':tuple(sorted(previous.keys()-current.keys())),'changed':tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}


def install_aliases_checked(group,aliases):
    rows=validate_aliases(group,aliases);installed=install_aliases(group,rows)
    for alias,target in rows.items(): require_alias(group,alias,target)
    return installed

def alias_manifest(group,aliases):
    if not isinstance(aliases,dict) or len(aliases)>100:raise ValueError("Invalid aliases")
    for alias,target in aliases.items():require_alias(group,alias,target)
    return dict(sorted(aliases.items()))

def alias_remove_many(group,aliases):
    rows=alias_manifest(group,aliases)
    if set(rows)&set(rows.values()):raise ValueError("Overlapping targets")
    for alias in rows:del group.commands[alias]
    return tuple(rows)

def alias_replace_plan(group,previous,current):
    before=alias_manifest(group,previous)
    probe=click.Group(commands={k:v for k,v in group.commands.items() if k not in before})
    if current:validate_aliases(probe,current)
    elif not isinstance(current,dict):raise ValueError("Invalid aliases")
    return alias_changes(before,current)

def alias_replace_registry(group,previous,current):
    plan=alias_replace_plan(group,previous,current)
    original=dict(group.commands)
    try:
        alias_remove_many(group,previous)
        if current:install_aliases_checked(group,current)
    except BaseException:
        group.commands.clear();group.commands.update(original);raise
    return plan

def alias_registry_snapshot(group):
    return dict(group.commands)

def alias_restore_registry(group,snapshot):
    if not isinstance(snapshot,dict) or any(not isinstance(k,str) or not isinstance(v,click.Command) for k,v in snapshot.items()):raise ValueError("Invalid snapshot")
    group.commands.clear();group.commands.update(snapshot);return group

def alias_transaction(group,previous,current):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        original=alias_registry_snapshot(group)
        alias_replace_registry(group,previous,current)
        try:yield group
        except BaseException:
            alias_restore_registry(group,original);raise
    return scope()

def alias_manifest_matches(group,aliases):
    try:alias_manifest(group,aliases);return True
    except (ValueError,LookupError):return False

def alias_require_canonical(group,aliases):
    rows=alias_manifest(group,aliases)
    if set(rows)&set(rows.values()):raise ValueError("Alias chains denied")
    return rows

def alias_visible_commands(group,aliases):
    rows=alias_require_canonical(group,aliases)
    return tuple(sorted(k for k,v in group.commands.items() if k not in rows and not v.hidden))
