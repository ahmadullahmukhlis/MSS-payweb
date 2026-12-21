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
