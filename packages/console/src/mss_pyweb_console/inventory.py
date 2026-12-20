from pyweb.console import Console

def command_names(console,*,namespace=None,include_aliases=False,maximum=1000):
    if not isinstance(console,Console):raise TypeError("Console required")
    if type(include_aliases) is not bool or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid inventory policy")
    if namespace is not None and (not isinstance(namespace,str) or not namespace or len(namespace)>128):raise ValueError("Invalid namespace")
    if len(console.commands)>maximum:raise ValueError("Command inventory exceeded")
    return tuple(sorted(name for name,command in console.commands.items() if (include_aliases or name==command.name) and (namespace is None or name.startswith(namespace+":"))))
