"""Artisan-style help, with no runtime dependency and safe plain-text output."""
import argparse
import os
import sys
import shutil
import textwrap

DESCRIPTIONS = {
    "new":"Create a new PyWeb application",
    "frontend":"Install a frontend starter",
    "dev":"Start the development server with automatic reload",
    "serve":"Start the application server",
    "route:list":"List registered application routes",
    "migrate":"Run pending database migrations",
    "migrate:status":"Show applied and pending migrations",
    "migrate:rollback":"Rollback the last migration",
    "migrate:plan":"Preview a migration or rollback",
    "migrate:history":"Show migration history",
    "migrate:diff":"Inspect database schema differences",
    "migrate:check":"Check for managed schema drift",
    "migrate:generate":"Generate a migration from model changes",
    "migrate:dump":"Export the managed database schema",
    "migrate:step":"Apply or roll back a number of migrations",
    "db:seed":"Populate the database using seeders",
    "queue:work":"Run the queue worker",
    "queue:once":"Process a single available job",
    "queue:stats":"Display queue state statistics",
    "queue:retry":"Retry a failed job",
    "queue:group":"Inspect a job group",
    "queue:callbacks":"Inspect job group callbacks",
    "queue:workers":"List registered queue workers",
    "queue:pause":"Pause a registered worker",
    "queue:resume":"Resume a registered worker",
    "queue:workers-prune":"Remove expired worker registrations",
    "queue:history":"Show recent job execution history",
    "queue:history-prune":"Remove expired execution history",
    "queue:cancel-group":"Cancel pending jobs in a group",
    "queue:dispatch":"Dispatch a registered job",
    "session:prune":"Remove expired browser sessions",
    "auth:providers":"List configured authentication providers",
    "auth:prune":"Remove expired authentication records",
    "key:generate":"Generate the application encryption key",
    "schedule:work":"Run the interval scheduler continuously",
    "schedule:run":"Run due interval tasks",
    "schedule:cron-run":"Run due cron tasks",
    "schedule:cron-work":"Run the cron scheduler continuously",
    "schedule:cron-list":"List registered cron tasks",
    "about":"Display framework and Python version",
    "test":"Run application tests",
    "build":"Build frontend assets",
    "list":"List available commands",
    "flag:set":"Set a feature flag",
    "flag:get":"Read a feature flag",
    "diagnostics:prune":"Remove old request diagnostics",
    "watchers:prune":"Remove old watcher records",
    "maintenance:status":"Show application maintenance status",
}
for _name,_description in {
    "init":"Generate local Docker configuration",
    "up":"Start local Docker services",
    "down":"Stop local Docker services",
    "status":"Show local Docker service status",
    "logs":"Display Docker service logs",
    "migrate":"Run migrations inside Docker",
    "test":"Run tests inside Docker",
}.items():
    DESCRIPTIONS["docker:"+_name]=_description
for _kind in ("resource","observer","validator","controller","model","middleware","provider","request","job","event","listener","service","policy","notification","factory","seeder","migration","test","command"):
    DESCRIPTIONS["make:"+_kind]="Create a new "+_kind+" class or file"

def color_enabled(stream, mode=None):
    if mode is False:return False
    if mode is True:return True
    return bool(getattr(stream,"isatty",lambda:False)()) and "NO_COLOR" not in os.environ and os.environ.get("TERM")!="dumb"

def paint(value,code,enabled):
    return "\x1b["+code+"m"+value+"\x1b[0m" if enabled else value

def descriptions(subparsers):
    declared={action.dest:action.help for action in subparsers._choices_actions}
    for name,parser in subparsers.choices.items():
        if not parser.description:
            parser.description=declared.get(name) or DESCRIPTIONS.get(name) or "Run "+name

def command_help(parser,subparsers,version,*,color=False,width=100):
    descriptions(subparsers)
    heading=lambda value:paint(value,"1;33",color)
    lines=[paint("MSS PayWeb "+version,"1;32",color),parser.description or "", "",heading("Usage:"),"  pyweb [options] <command> [arguments]", "",heading("Options:")]
    for label,desc in [("-h, --help","Display help"),("--version","Display framework version"),("--debug","Show migration exception traceback"),("--ansi","Force colored output"),("--no-ansi","Disable colored output")]:
        lines.append("  "+paint(label.ljust(24),"32",color)+desc)
    lines.extend(["",heading("Available commands:")])
    groups={}
    for name,child in sorted(subparsers.choices.items()):
        namespace=name.split(":",1)[0] if ":" in name else ""
        groups.setdefault(namespace,[]).append((name,child.description))
    longest=max((len(name) for name in subparsers.choices),default=0)
    column=min(longest+3,max(16,width//2))
    for namespace in sorted(groups):
        if namespace:lines.append(" "+heading(namespace))
        for name,desc in groups[namespace]:
            if len(name)>=column:
                lines.append("  "+paint(name,"32",color))
                indent=" "*(column+2)
                lines.extend(indent+part for part in textwrap.wrap(desc,width=max(20,width-len(indent))))
            else:
                chunks=textwrap.wrap(desc,width=max(20,width-column-2)) or [""]
                lines.append("  "+paint(name.ljust(column),"32",color)+chunks[0])
                lines.extend(" "*(column+2)+part for part in chunks[1:])
        lines.append("")
    return "\n".join(lines).rstrip()+"\n"

class ProfessionalParser(argparse.ArgumentParser):
    color_mode=None
    command_table=None
    framework_version=""
    def print_help(self,file=None):
        stream=file or sys.stdout
        color=color_enabled(stream,self.color_mode)
        if self.command_table is not None:
            width=shutil.get_terminal_size((100,24)).columns
            stream.write(command_help(self,self.command_table,self.framework_version,color=color,width=max(40,width)))
        else:
            text=self.format_help()
            lines=[]
            for line in text.splitlines():
                if line.startswith("usage:"):
                    line=paint("Usage:","1;33",color)+line[6:]
                elif line and not line[0].isspace() and line.endswith(":"):
                    line=paint(line[0].upper()+line[1:],"1;33",color)
                lines.append(line)
            stream.write("\n".join(lines)+"\n")
    def error(self,message):
        stream=sys.stderr
        if self.command_table is not None:
            # argparse reports an invalid subcommand as "argument command: invalid choice".
            import re
            match=re.match(r"argument command: invalid choice: (.+?) \\(choose from ",str(message))
            if match:
                from .cli_command_search import unknown_command
                import ast
                try:name=ast.literal_eval(match.group(1))
                except (ValueError,SyntaxError):name=match.group(1)
                message=unknown_command(str(name),self.command_table.choices)
        stream.write(paint("ERROR","1;31",color_enabled(stream,self.color_mode))+"  "+str(message)+"\n")
        stream.write("Run '"+self.prog+" --help' for available options.\n")
        self.exit(2)
