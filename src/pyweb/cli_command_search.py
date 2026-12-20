"""Search registered CLI commands without executing them."""
from difflib import get_close_matches
from .cli_tables import show_records

def find_commands(rows, *, query=None, namespace=None):
    words=(query or "").casefold().split()
    namespace=namespace.casefold() if namespace else None
    return [row for row in rows if (not namespace or row["name"].casefold().startswith(namespace+":")) and all(word in (row["name"]+" "+row["description"]).casefold() for word in words)]

def suggestions(name, names):
    if not isinstance(name,str) or len(name)>200:
        return []
    return get_close_matches(name,sorted(set(names)),n=3,cutoff=0.55)

def unknown_command(name,names):
    from .cli_tables import clean_cell
    message="Unknown command: "+clean_cell(name)
    matches=suggestions(name,names)
    if matches:
        message+=". Did you mean: "+", ".join(matches)+"?"
    return message

def show_matches(rows, *, color_mode=None, stream=None):
    show_records("Matching commands",("Command","Description"),[{"Command":row["name"],"Description":row["description"]} for row in rows],color_mode=color_mode,stream=stream)
