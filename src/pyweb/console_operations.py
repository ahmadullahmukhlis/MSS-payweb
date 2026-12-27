import re
from contextlib import contextmanager
from .distributed import Leases

def completion(shell,names):
    """Generate bounded shell completion scripts for registered command names."""
    from itertools import islice
    if isinstance(names, (str, bytes)):
        raise ValueError("Expected command names")
    supplied = tuple(islice(names, 201))
    if len(supplied) > 200:
        raise ValueError("Completion command budget exceeded")
    names = sorted(set(command_name(name) for name in supplied))
    words = " ".join(names)
    if shell=="bash":return "complete -W '"+words+"' pyweb"
    if shell=="zsh":return "#compdef pyweb\n_arguments '1:command:("+words+")'"
    if shell=="fish":
        return "\n".join("complete -c pyweb -f -n '__fish_use_subcommand' -a '"+name+"'" for name in names)
    if shell=="powershell":
        values = ", ".join("'"+name+"'" for name in names)
        return ("Register-ArgumentCompleter -Native -CommandName pyweb -ScriptBlock {\n"
                "    param($wordToComplete, $commandAst, $cursorPosition)\n"
                "    if ($commandAst.CommandElements.Count -gt 2) { return }\n"
                "    @("+values+") | Where-Object { $_.StartsWith($wordToComplete, [System.StringComparison]::OrdinalIgnoreCase) } | ForEach-Object {\n"
                "        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)\n"
                "    }\n}")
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

def command_name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z][a-z0-9:-]{0,180}",value):raise ValueError("Invalid command name")
    return value

def command_registry(commands):
    if not isinstance(commands,dict) or not 1<=len(commands)<=200:raise ValueError("Invalid command registry")
    for name,callback in commands.items():
        command_name(name)
        if not callable(callback):raise TypeError("Expected callback")
    return dict(commands)

def command_arguments(args):
    if not isinstance(args,(list,tuple)) or len(args)>100 or any(not isinstance(v,str) or len(v)>4096 or "\x00" in v for v in args):raise ValueError("Invalid arguments")
    return tuple(args)

def command_plan(commands,steps):
    from itertools import islice
    commands=command_registry(commands);rows=tuple(islice(steps,101))
    if len(rows)>100:raise ValueError("Too many steps")
    result=[]
    for name,args in rows:
        if command_name(name) not in commands:raise KeyError(name)
        result.append((name,command_arguments(args)))
    return tuple(result)

def command_authorize(actor,plan,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name,args) is not True for name,args in plan):raise PermissionError("Command denied")
    return plan

def command_execute(commands,name,args,*,actor,authorize):
    from .orm_tools import sync_call
    commands=command_registry(commands)
    plan=command_authorize(actor,command_plan(commands,[(name,args)]),authorize)
    return sync_call(commands[name],*plan[0][1])

def command_pipeline(commands,steps,*,actor,authorize,observe=None):
    from .orm_tools import sync_call
    commands=command_registry(commands);plan=command_authorize(actor,command_plan(commands,steps),authorize)
    if observe is not None and not callable(observe):raise TypeError("Invalid observer")
    results=[]
    for name,args in plan:
        if observe:sync_call(observe,name,"start")
        try:result=sync_call(commands[name],*args)
        except Exception:
            if observe:sync_call(observe,name,"failed")
            raise
        results.append(result)
        if observe:sync_call(observe,name,"completed")
    return tuple(results)

def command_locked_pipeline(db,lock,commands,steps,*,actor,authorize,ttl=300,observe=None):
    plan=command_plan(commands,steps);command_authorize(actor,plan,authorize)
    with isolated_command(db,lock,ttl):return command_pipeline(commands,plan,actor=actor,authorize=authorize,observe=observe)

def command_dry_run(commands,steps,*,actor,authorize):
    plan=command_authorize(actor,command_plan(commands,steps),authorize)
    return {"steps":tuple(name for name,_ in plan),"argument_counts":tuple(len(args) for _,args in plan)}

def command_guard(commands,authorize):
    commands=command_registry(commands)
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda actor,name,args:command_execute(commands,name,args,actor=actor,authorize=authorize)
