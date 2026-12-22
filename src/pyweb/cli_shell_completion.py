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
