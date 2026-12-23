"""Static, shell-safe command and long-option completions."""
import re

def option_inventory(parsers):
    result={}
    for name,parser in sorted(parsers.items()):
        if not re.fullmatch(r"[a-z][a-z0-9:-]*",name):
            raise ValueError("Invalid command name")
        result[name]=sorted({option for action in parser._actions for option in action.option_strings if re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*",option)})
    return result

def shell_completion(shell, parsers):
    commands=option_inventory(parsers)
    names=" ".join(commands)
    if shell=="bash":
        lines=["_pyweb_complete() {",'  local cur="${COMP_WORDS[COMP_CWORD]}" cmd="" word choices',"  local i",'  for ((i=1; i<COMP_CWORD; i++)); do','    word="${COMP_WORDS[i]}"','    case "$word" in',f"      {'|'.join(commands) or '__none__'}) cmd=\"$word\"; break ;;","    esac","  done",'  case "$cmd" in']
        for name,options in commands.items():
            lines.append(f"    {name}) choices='{ ' '.join(options)}' ;;")
        lines.extend([f"    *) choices='{names} --help --version --ansi --no-ansi --debug' ;;","  esac",'  mapfile -t COMPREPLY < <(compgen -W "$choices" -- "$cur")',"}","complete -F _pyweb_complete pyweb"])
        return "\n".join(lines)
    if shell=="zsh":
        lines=["#compdef pyweb","_pyweb() {","  local cmd word","  for word in \"${words[@]:1}\"; do",'    case "$word" in',f"      {'|'.join(commands) or '__none__'}) cmd=\"$word\"; break ;;","    esac","  done",'  case "$cmd" in']
        for name,options in commands.items():
            lines.append(f"    {name}) compadd -- {' '.join(options)} ;;")
        lines.extend([f"    *) compadd -- {names} --help --version --ansi --no-ansi --debug ;;","  esac","}","_pyweb \"$@\""])
        return "\n".join(lines)
    if shell=="fish":
        lines=["complete -c pyweb -f"]
        for option in ("help","version","ansi","no-ansi","debug"):
            lines.append(f"complete -c pyweb -n '__fish_use_subcommand' -l {option}")
        for name,options in commands.items():
            lines.append(f"complete -c pyweb -n '__fish_use_subcommand' -a '{name}'")
            for option in options:
                lines.append(f"complete -c pyweb -n '__fish_seen_subcommand_from {name}' -l {option[2:]}")
        return "\n".join(lines)
    raise ValueError("Unsupported shell")

def completion_shells():
    return ("bash","zsh","fish")

def completion_command_names(parsers):
    return tuple(option_inventory(parsers))

def completion_options(parsers,command):
    rows=option_inventory(parsers)
    if command not in rows:raise LookupError("Unknown command")
    return tuple(rows[command])

def completion_candidates(parsers,prefix="",*,command=None):
    if not isinstance(prefix,str) or len(prefix)>128:raise ValueError("Invalid prefix")
    values=completion_command_names(parsers) if command is None else completion_options(parsers,command)
    return tuple(v for v in values if v.startswith(prefix))

def completion_inventory_document(parsers):
    return {name:tuple(options) for name,options in option_inventory(parsers).items()}

def completion_inventory_changes(previous,current):
    a,b=completion_inventory_document(previous),completion_inventory_document(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"options":{k:{"added":tuple(sorted(set(b[k])-set(a[k]))),"removed":tuple(sorted(set(a[k])-set(b[k])))} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]}}

def completion_require_compatible(previous,current):
    result=completion_inventory_changes(previous,current)
    if result["removed"] or any(v["removed"] for v in result["options"].values()):raise ValueError("Completion compatibility failure")
    return result

def completion_bundle(parsers):
    return {shell:shell_completion(shell,parsers) for shell in completion_shells()}

def completion_bundle_digest(parsers):
    import hashlib,json
    return hashlib.sha256(json.dumps(completion_bundle(parsers),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def completion_validate_script(shell,parsers,script):
    if shell not in completion_shells() or not isinstance(script,str):raise ValueError("Invalid completion script")
    if script!=shell_completion(shell,parsers):raise ValueError("Completion script differs from generated inventory")
    return True

def completion_namespaces(parsers):
    return tuple(sorted({name.split(":")[0] for name in completion_command_names(parsers)}))

def completion_namespace_commands(parsers,namespace):
    if not isinstance(namespace,str) or not re.fullmatch(r"[a-z][a-z0-9-]*",namespace): raise ValueError("invalid namespace")
    return tuple(n for n in completion_command_names(parsers) if n==namespace or n.startswith(namespace+":"))

def completion_option_commands(parsers,option):
    if not isinstance(option,str) or not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*",option): raise ValueError("invalid option")
    return tuple(name for name,options in option_inventory(parsers).items() if option in options)

def completion_shared_options(parsers,commands):
    names=tuple(commands)
    if not names: raise ValueError("empty selection")
    sets=[set(completion_options(parsers,name)) for name in names]
    return tuple(sorted(set.intersection(*sets)))

def completion_unique_options(parsers,command):
    target=set(completion_options(parsers,command))
    others={v for name,options in option_inventory(parsers).items() if name!=command for v in options}
    return tuple(sorted(target-others))

def completion_stats(parsers):
    rows=option_inventory(parsers)
    return {"commands":len(rows),"options":len({v for opts in rows.values() for v in opts}),"namespaces":len(completion_namespaces(parsers))}

def completion_script_digest(shell,parsers):
    import hashlib
    return hashlib.sha256(shell_completion(shell,parsers).encode()).hexdigest()

def completion_script_verify(shell,parsers,digest):
    import hmac
    return hmac.compare_digest(completion_script_digest(shell,parsers),digest)

def completion_write_script(shell,parsers,path,*,overwrite=False):
    from pathlib import Path
    if type(overwrite) is not bool: raise ValueError("invalid overwrite policy")
    script=shell_completion(shell,parsers)
    path=Path(path)
    with path.open("w" if overwrite else "x",encoding="utf-8") as stream: stream.write(script)
    return path

def completion_verify_file(shell,parsers,path):
    from pathlib import Path
    with Path(path).open("rb") as stream: data=stream.read(1048577)
    if len(data)>1048576: raise ValueError("script too large")
    return completion_validate_script(shell,parsers,data.decode())
