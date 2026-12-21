"""Artisan-inspired application console, using argparse and trusted project code."""
from dataclasses import dataclass
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import argparse,inspect,keyword,re,sys

@dataclass(frozen=True)
class CommandResult:
    code:int
    stdout:str
    stderr:str

    def assert_exit_code(self, expected):
        if type(expected) is not int or not 0 <= expected <= 255:
            raise ValueError("Invalid expected exit code")
        if self.code != expected:
            raise AssertionError(f"Expected exit code {expected}, got {self.code}")
        return self

    def assert_success(self):
        return self.assert_exit_code(0)

    def assert_failure(self):
        if self.code == 0:
            raise AssertionError("Expected a nonzero exit code")
        return self

    def assert_output(self, expected, *, exact=False, stderr=False):
        if not isinstance(expected, str) or type(exact) is not bool or type(stderr) is not bool:
            raise TypeError("Invalid output assertion")
        actual = self.stderr if stderr else self.stdout
        if (actual != expected if exact else expected not in actual):
            raise AssertionError("Command output did not match expectation")
        return self

    def assert_no_output(self, *, stderr=False):
        return self.assert_output("", exact=True, stderr=stderr)

    def assert_missing_output(self, unexpected, *, stderr=False):
        if not isinstance(unexpected, str) or not unexpected or type(stderr) is not bool:
            raise TypeError("Invalid output assertion")
        if unexpected in (self.stderr if stderr else self.stdout):
            raise AssertionError("Command output contained unexpected text")
        return self

    def assert_output_lines(self, lines, *, stderr=False):
        if not isinstance(lines,(list,tuple)) or any(not isinstance(line,str) for line in lines): raise TypeError('Expected output lines')
        if (self.stderr if stderr else self.stdout).splitlines()!=list(lines): raise AssertionError('Unexpected output lines')
        return self

    def assert_output_order(self, *parts, stderr=False):
        actual=self.stderr if stderr else self.stdout
        cursor=0
        for part in parts:
            if not isinstance(part,str) or not part: raise ValueError('Expected nonempty output fragment')
            index=actual.find(part,cursor)
            if index<0: raise AssertionError('Missing ordered output fragment')
            cursor=index+len(part)
        return self

    def assert_output_count(self, part, count, *, stderr=False):
        if not isinstance(part,str) or not part or type(count) is not int or count<0: raise ValueError('Invalid output count')
        if (self.stderr if stderr else self.stdout).count(part)!=count: raise AssertionError('Unexpected output count')
        return self

    def assert_output_starts_with(self, prefix, *, stderr=False):
        if not (self.stderr if stderr else self.stdout).startswith(prefix): raise AssertionError('Unexpected output prefix')
        return self

    def assert_output_ends_with(self, suffix, *, stderr=False):
        if not (self.stderr if stderr else self.stdout).endswith(suffix): raise AssertionError('Unexpected output suffix')
        return self

    def assert_output_matches(self, pattern, *, stderr=False):
        if re.search(pattern,self.stderr if stderr else self.stdout) is None: raise AssertionError('Output pattern did not match')
        return self

    def assert_output_not_matches(self, pattern, *, stderr=False):
        if re.search(pattern,self.stderr if stderr else self.stdout) is not None: raise AssertionError('Unexpected output pattern')
        return self

    def assert_json_output(self, expected, *, stderr=False):
        from .json_serialization import strict_loads, json_equal
        try: actual=strict_loads(self.stderr if stderr else self.stdout)
        except ValueError: raise AssertionError('Expected JSON output') from None
        if not json_equal(actual,expected): raise AssertionError('Unexpected JSON output')
        return self

    def assert_line_count(self, expected, *, stderr=False):
        if type(expected) is not int or expected<0: raise ValueError('Invalid line count')
        if len((self.stderr if stderr else self.stdout).splitlines())!=expected: raise AssertionError('Unexpected line count')
        return self

    def assert_exit_code_in(self, codes):
        if not isinstance(codes,(tuple,list,set,frozenset)) or not codes or any(type(code) is not int or not 0<=code<=255 for code in codes): raise ValueError('Invalid exit codes')
        if self.code not in codes: raise AssertionError('Unexpected exit code')
        return self

    def assert_stdout(self,expected):
        return self.assert_output(expected,exact=True)

    def assert_stderr(self,expected):
        return self.assert_output(expected,exact=True,stderr=True)

    def assert_silent(self):
        return self.assert_no_output().assert_no_output(stderr=True)

    def assert_output_contains_all(self,*parts,stderr=False):
        for part in parts: self.assert_output(part,stderr=stderr)
        return self

    def assert_output_contains_any(self,*parts,stderr=False):
        if not parts or any(not isinstance(p,str) or not p for p in parts): raise ValueError('Expected nonempty fragments')
        if not any(p in (self.stderr if stderr else self.stdout) for p in parts): raise AssertionError('No expected fragments found')
        return self

    def assert_output_contains_none(self,*parts,stderr=False):
        for part in parts: self.assert_missing_output(part,stderr=stderr)
        return self

    def assert_has_line(self,line,*,stderr=False):
        if not isinstance(line,str): raise TypeError('Expected line')
        if line not in (self.stderr if stderr else self.stdout).splitlines(): raise AssertionError('Missing output line')
        return self

    def assert_missing_line(self,line,*,stderr=False):
        if not isinstance(line,str): raise TypeError('Expected line')
        if line in (self.stderr if stderr else self.stdout).splitlines(): raise AssertionError('Unexpected output line')
        return self

    def assert_output_byte_limit(self,maximum,*,stderr=False):
        if type(maximum) is not int or maximum<0: raise ValueError('Invalid byte limit')
        if len((self.stderr if stderr else self.stdout).encode('utf-8'))>maximum: raise AssertionError('Output exceeds byte limit')
        return self

    def assert_exit_code_not_in(self,codes):
        if not isinstance(codes,(tuple,list,set,frozenset)) or not codes or any(type(code) is not int or not 0<=code<=255 for code in codes): raise ValueError('Invalid exit codes')
        if self.code in codes: raise AssertionError('Unexpected exit code')
        return self

class Command:
    name=""
    description=""
    aliases=()
    isolation_ttl=None
    def isolation_database(self):
        raise NotImplementedError("Configure the shared command database")
    def configure(self,parser):
        """Declare positional arguments and options."""
    def handle(self,args):
        raise NotImplementedError
    def info(self,message):
        print(message)
    def error(self,message):
        print(message,file=sys.stderr)
    def success(self,message,*,stream=None,color_mode=None):
        from .cli_components import message as emit
        emit(message,level='success',stream=stream,color_mode=color_mode)
    def warning(self,message,*,stream=None,color_mode=None):
        from .cli_components import message as emit
        emit(message,level='warning',stream=stream,color_mode=color_mode)
    def panel(self,title,body,*,stream=None,color_mode=None,width=None):
        from .cli_components import panel
        return panel(title,body,stream=stream,color_mode=color_mode,width=width)
    def table(self,headers,rows,*,stream=None,width=None):
        from .cli_components import table
        return table(headers,rows,stream=stream,width=width)
    def confirm(self,label,*,default=False,prompts=None):
        from .cli_components import confirm
        return confirm(label,default=default,prompts=prompts)
    def progress(self,total,*,label='Progress',stream=None,width=24):
        from .cli_progress import Progress
        return Progress(total,label=label,stream=stream,width=width)
    def spinner(self,label,*,stream=None,interval=0.12,color_mode=None):
        from .cli_spinner import Spinner
        return Spinner(label,stream=stream,interval=interval,color_mode=color_mode)
    def status(self,label,*,stream=None,color_mode=None):
        from .cli_progress import status
        return status(label,stream=stream,color_mode=color_mode)

class Console:
    def __init__(self):
        self.commands={}
    def register(self,command):
        if not isinstance(command,Command):raise TypeError("Expected Command instance")
        names=(command.name,*command.aliases)
        if len(set(names))!=len(names) or any(not isinstance(n,str) or not re.fullmatch(r"[a-z][a-z0-9-]*(?::[a-z][a-z0-9-]*)*",n) for n in names):raise ValueError("Invalid command name or alias")
        if any(n in self.commands for n in names):raise ValueError("Duplicate command name")
        self.commands.update({n:command for n in names})
        return command
    def discover(self,root="."):
        folder=Path(root).resolve()/"app/commands"
        if not folder.is_dir():return self
        for path in sorted(folder.glob("*.py")):
            if path.name.startswith("_"):continue
            if path.is_symlink():raise ValueError("Command file cannot be a symlink")
            spec=spec_from_file_location("_pyweb_command_"+path.stem,path)
            module=module_from_spec(spec)
            spec.loader.exec_module(module)
            for obj in vars(module).values():
                if inspect.isclass(obj) and obj is not Command and issubclass(obj,Command) and obj.__module__==module.__name__:
                    self.register(obj())
        return self
    def register_providers(self,providers):
        for provider in providers:
            provider.commands(self)
        return self
    def attach(self,subparsers):
        for name,command in self.commands.items():
            if name!=command.name:continue
            parser=subparsers.add_parser(name,aliases=list(command.aliases),help=command.description,description=command.description)
            command.configure(parser)
            parser.set_defaults(_application_command=command)
    def execute(self,command,args):
        if command.isolation_ttl is not None:
            from .console_operations import isolated_command, CommandBusy
            try:
                with isolated_command(command.isolation_database(),command.name,command.isolation_ttl):
                    result=command.handle(args)
            except CommandBusy:
                command.error('Command already running');return 75
        else:result=command.handle(args)
        if inspect.isawaitable(result):
            if inspect.iscoroutine(result):result.close()
            raise TypeError("Console commands must be synchronous")
        if result is None:return 0
        if type(result) is not int or not 0<=result<=255:raise ValueError("Invalid command exit code")
        return result
    def call(self,name,arguments=()):
        command=self.commands.get(name)
        if command is None:raise ValueError("Unknown command")
        parser=argparse.ArgumentParser(prog=name)
        command.configure(parser)
        try:return self.execute(command,parser.parse_args(list(arguments)))
        except SystemExit as exc:return int(exc.code or 0)
    def capture(self,name,arguments=()):
        out,err=StringIO(),StringIO()
        with redirect_stdout(out),redirect_stderr(err):
            code=self.call(name,arguments)
        return CommandResult(code,out.getvalue(),err.getvalue())

    def has(self,name):
        return isinstance(name,str) and name in self.commands

    def names(self,*,include_aliases=False):
        if type(include_aliases) is not bool: raise TypeError('Expected boolean')
        return tuple(sorted(n for n,cmd in self.commands.items() if include_aliases or n==cmd.name))

    def command(self,name):
        return self.commands[name]

    def aliases(self,name):
        return tuple(self.command(name).aliases)

    def unregister(self,name):
        cmd=self.commands.get(name)
        if cmd is None: return False
        for key in tuple(self.commands):
            if self.commands[key] is cmd: del self.commands[key]
        return True

    def catalog(self):
        return tuple({'name':n,'aliases':self.aliases(n),'description':self.command(n).description} for n in self.names())

    def find(self,term):
        if not isinstance(term,str) or not term.strip() or len(term)>256: raise ValueError('Invalid command search')
        term=term.casefold()
        return tuple(row for row in self.catalog() if term in (row['name']+' '+row['description']+' '+' '.join(row['aliases'])).casefold())

    def namespaces(self):
        return tuple(sorted({n.rsplit(':',1)[0] for n in self.names() if ':' in n}))

    def help_text(self,name):
        command=self.command(name)
        parser=argparse.ArgumentParser(prog=name,description=command.description)
        command.configure(parser)
        return parser.format_help()

    def capture_many(self,items,*,stop_on_failure=True):
        if type(stop_on_failure) is not bool or not isinstance(items,(tuple,list)) or not 1<=len(items)<=32 or any(not isinstance(item,(tuple,list)) or len(item)!=2 or not self.has(item[0]) or not isinstance(item[1],(tuple,list)) or any(not isinstance(a,str) for a in item[1]) for item in items): raise ValueError('Invalid command batch')
        results=[]
        for name,args in items:
            result=self.capture(name,args);results.append(result)
            if stop_on_failure and result.code!=0: break
        return tuple(results)

    def canonical_name(self,name):
        return self.command(name).name

    def is_alias(self,name):
        return self.has(name) and self.canonical_name(name)!=name

    def command_count(self):
        return len(self.names())

    def alias_count(self):
        return len(self.names(include_aliases=True))-self.command_count()

    def namespace_commands(self,namespace):
        if not isinstance(namespace,str) or not re.fullmatch(r'[a-z][a-z0-9-]*(?::[a-z][a-z0-9-]*)*',namespace): raise ValueError('Invalid namespace')
        return tuple(n for n in self.names() if n.startswith(namespace+':'))

    def alias_catalog(self):
        return {name:self.canonical_name(name) for name in self.names(include_aliases=True) if self.is_alias(name)}

    def description(self,name):
        return self.command(name).description

    def unregister_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(n,str) for n in names): raise ValueError('Invalid command selection')
        return sum(self.unregister(n) for n in names)

    def clear(self):
        count=self.command_count()
        self.commands.clear()
        return count

    def call_many(self,items,*,stop_on_failure=True):
        if type(stop_on_failure) is not bool or not isinstance(items,(list,tuple)) or not 1<=len(items)<=32 or any(not isinstance(item,(list,tuple)) or len(item)!=2 or not self.has(item[0]) or not isinstance(item[1],(list,tuple)) or any(not isinstance(a,str) for a in item[1]) for item in items): raise ValueError('Invalid command batch')
        results=[]
        for name,args in items:
            code=self.call(name,args); results.append(code)
            if stop_on_failure and code!=0: break
        return tuple(results)

def generate_command(name,root="."):
    if not isinstance(name,str) or not name.isidentifier() or keyword.iskeyword(name) or not name.isascii() or not name[0].isupper():raise ValueError("Expected ASCII class name")
    root=Path(root)
    if not (root/"main.py").is_file():raise ValueError("Run inside a PyWeb project")
    command=re.sub(r"(?<!^)(?=[A-Z])","-",name).lower()
    target=root/"app/commands"/(name+".py")
    target.parent.mkdir(parents=True,exist_ok=True)
    source=f'''from pyweb.console import Command

class {name}(Command):
    name = "{command}"
    description = "Describe this command"

    def configure(self, parser):
        parser.add_argument("--name", default="World")

    def handle(self, args):
        self.info(f"Hello {{args.name}}")
        return 0
'''
    with target.open("x",encoding="utf-8") as stream:stream.write(source)
    return target

def command_inventory(subparsers,namespace=None):
    result=[]
    for name,parser in sorted(subparsers.choices.items()):
        if namespace and not name.startswith(namespace+":"):continue
        result.append({"name":name,"description":parser.description or ""})
    return result
