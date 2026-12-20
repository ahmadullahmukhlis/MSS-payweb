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
