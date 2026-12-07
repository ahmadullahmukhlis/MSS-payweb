import re
from contextlib import contextmanager
from .distributed import Leases

def completion(shell,names):
    names=sorted(set(names))
    if any(not re.fullmatch(r"[a-z][a-z0-9:-]*",name) for name in names):raise ValueError("Invalid command name")
    words=" ".join(names)
    if shell=="bash":return "complete -W '"+words+"' pyweb"
    if shell=="zsh":return "#compdef pyweb\n_arguments '1:command:("+words+")'"
    raise ValueError("Unsupported shell")

class CommandBusy(RuntimeError):pass

@contextmanager
def isolated_command(db,name,ttl=300):
    if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9:-]{0,180}",name):raise ValueError("Invalid command name")
    if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid lease TTL")
    leases=Leases(db);key="console:"+name;owner=leases.acquire(key,ttl)
    if owner is None:raise CommandBusy("Command already running")
    try:yield
    finally:leases.release(key,owner)
