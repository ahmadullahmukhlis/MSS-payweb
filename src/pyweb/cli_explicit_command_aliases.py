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
