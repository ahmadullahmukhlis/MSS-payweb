import argparse,importlib,sys,re,subprocess,os,time,datetime
from pathlib import Path
from . import __version__
from .scaffold import FRONTENDS,new_project,frontend
from .cli_presentation import ProfessionalParser, descriptions

def _stop_frontend(process):
    """Stop the isolated npm process group and reap the child on every exit."""
    import signal
    def send(sig):
        try:
            os.killpg(process.pid,sig)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        send(signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        send(signal.SIGKILL)
        process.wait(timeout=10)


def project():
    if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb application directory')
    sys.path.insert(0,str(Path.cwd()))
    return importlib.import_module('main')
GENERATORS={

'resource':('resources','from pydantic import BaseModel\nfrom pyweb.resources import Resource\n\nclass {name}Fields(BaseModel):\n    id: int\n\nclass {name}(Resource):\n    schema = {name}Fields\n'),
'observer':('observers','class {name}:\n    def after_insert(self, target, connection):\n        pass\n'),
'validator':('requests','from pyweb.validation import Validator\n\nclass {name}(Validator):\n    def __init__(self):\n        super().__init__({{}}, reject_unknown=True)\n'),
'controller':('controllers','class {name}:\n    def index(self):\n        return {{"message": "{name}"}}\n'),
'model':('models','from pyweb import Model\nfrom sqlalchemy.orm import Mapped, mapped_column\n\nclass {name}(Model):\n    __tablename__ = "{table}"\n    id: Mapped[int] = mapped_column(primary_key=True)\n'),
'middleware':('middleware','from starlette.middleware.base import BaseHTTPMiddleware\n\nclass {name}(BaseHTTPMiddleware):\n    async def dispatch(self, request, call_next):\n        return await call_next(request)\n'),
'provider':('providers','from pyweb import ServiceProvider\n\nclass {name}(ServiceProvider):\n    def register(self, container):\n        pass\n    def boot(self, app):\n        pass\n'),
'request':('requests','from pydantic import BaseModel\n\nclass {name}(BaseModel):\n    pass\n'),
'job':('jobs','class {name}:\n    def handle(self, payload):\n        raise NotImplementedError\n'),
'event':('events','from dataclasses import dataclass\n\n@dataclass\nclass {name}:\n    payload: dict\n'),
'listener':('listeners','class {name}:\n    def handle(self, event):\n        raise NotImplementedError\n'),
'service':('services','class {name}:\n    pass\n'),
'policy':('policies','class {name}:\n    def allows(self, user, resource):\n        return False\n'),
'notification':('notifications','class {name}:\n    def message(self):\n        raise NotImplementedError\n'),
'factory':('../database/factories','def {name}():\n    return {{}}\n'),
'seeder':('../database','def {name}(db):\n    pass\n'),
}
def generator_source_plan(kind,name):
    from .cli_generators import identifier
    identifier(name)
    if kind=='migration':
        target=Path('database/migrations')/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d%H%M%S%f')+'_'+name+'.py')
        content='import sqlalchemy as sa\n\ndef upgrade(op):\n    raise NotImplementedError("Write the schema upgrade")\n\ndef downgrade(op):\n    raise NotImplementedError("Write the schema downgrade")\n'
    elif kind=='test':
        target=Path('tests')/('test_'+name.lower()+'.py'); content='def test_'+name.lower()+'():\n    raise NotImplementedError("Write assertions")\n'
    else:
        folder,template=GENERATORS[kind]
        directory=Path(folder.removeprefix('../')) if folder.startswith('../') else Path('app')/folder
        target=directory/(name+'.py')
        content=template.format(name=name,table=re.sub(r'(?<!^)(?=[A-Z])','_',name).lower()+'s')
    return {str(target):content}


def generate(kind,name):
    from .cli_generators import write_plan
    return write_plan(generator_source_plan(kind,name))[0]

def main(argv=None):
    # Delegate this namespace before application discovery or argparse processing.
    values=list(sys.argv[1:] if argv is None else argv)
    if values and values[0]=="ecosystem":
        from .ecosystem_cli import main as ecosystem
        return ecosystem(values[1:])
    # Consume presentation flags only before the command, or on listing/help.
    # Never consume flags passed to subprocess commands such as docker:exec.
    color_mode=None
    while values and values[0] in ("--ansi","--no-ansi"):
        color_mode=values.pop(0)=="--ansi"
    if values and values[0] in ("list","help","--help","-h"):
        for flag in ("--ansi","--no-ansi"):
            if flag in values:
                color_mode=flag=="--ansi"
                values.remove(flag)
    argv=values or ["list"]
    from .console import Console, generate_command, command_inventory
    console=Console()
    parser=ProfessionalParser(prog='pyweb',description='Independent Laravel-inspired Python framework')
    parser.color_mode=color_mode
    parser.framework_version=__version__
    parser.add_argument('--version',action='version',version=__version__)
    parser.add_argument('--debug',action='store_true',help='Show migration exception traceback (may contain sensitive SQL)')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('new');p.add_argument('name');p.add_argument('--frontend',choices=FRONTENDS,default='html');p.add_argument('--install-frontend',action='store_true');p.add_argument('--json',action='store_true',help='Print project creation summary as JSON')
    sub.add_parser('ecosystem',help='Install ecosystem assets, schemas and generated routes')
    sub.add_parser('new:interactive',help='Create a project using interactive prompts')
    sub.add_parser('livewire:install',help='Install Livewire authentication and dashboard starter')
    p=sub.add_parser('format',help='Format Python source with Ruff');p.add_argument('--check',action='store_true');p.add_argument('paths',nargs='*')
    p=sub.add_parser('lint',help='Lint Python source with Ruff');p.add_argument('--fix',action='store_true');p.add_argument('paths',nargs='*')
    p=sub.add_parser('quality:check',help='Check lint and formatting without edits');p.add_argument('paths',nargs='*')
    for name in ('format','lint','quality:check'):
        sub.choices[name].add_argument('--timeout',type=int,help='Per-command timeout in seconds (1-3600)')
    p=sub.add_parser('docker:init',help='Generate a local Docker Compose stack');p.add_argument('--wheel',required=True);p.add_argument('--database',choices=['postgres','mysql','sqlite'],default='postgres');p.add_argument('--port',type=int,default=8000);p.add_argument('--frontend',action='store_true');p.add_argument('--frontend-port',type=int,default=5173);p.add_argument('--mailpit',action='store_true');p.add_argument('--mail-port',type=int,default=8025)
    for action in ('up','down','status','logs','migrate','test'):sub.add_parser('docker:'+action)
    output=sub.choices['docker:status'].add_mutually_exclusive_group()
    output.add_argument('--table',action='store_true',help='Display a service status table')
    output.add_argument('--json',action='store_true',help='Display structured service status')
    p=sub.add_parser('docker:exec',help='Execute a trusted command in the app container');p.add_argument('arguments',nargs=argparse.REMAINDER)
    p=sub.add_parser('frontend');p.add_argument('kind',choices=FRONTENDS);p.add_argument('--install',action='store_true')
    sub.add_parser('passkeys:install',help='Generate the passkey browser client')
    sub.add_parser('components:install',help='Generate reactive component browser client')
    sub.add_parser('components:live-install',help='Generate stateful reactive browser client')
    sub.add_parser('components:prune',help='Delete expired stateful component instances')
    sub.add_parser('components:uploads-prune',help='Delete expired temporary component files')
    p=sub.add_parser('inertia:install',help='Generate React, Vue or Svelte Inertia integration');p.add_argument('--frontend',choices=['react','vue','svelte'],default='react')
    sub.add_parser('inertia:build',help='Build installed Inertia frontend')
    sub.add_parser('platform:prune',help='Remove expired cache, leases and old broadcasts')
    p=sub.add_parser('diagnostics:prune');p.add_argument('--days',type=int,default=7)
    p=sub.add_parser('watchers:prune');p.add_argument('--days',type=int,default=7)
    for action in ('status','clear','prune'):
        p=sub.add_parser('cache:'+action,help='Manage database cache namespace: '+action)
        p.add_argument('--namespace',default='default',help='Database cache namespace')
        p.add_argument('--json',action='store_true',help='Print structured results')
        if action=='clear':p.add_argument('--yes',action='store_true',help='Confirm namespace deletion')
        if action=='prune':p.add_argument('--limit',type=int,default=500,help='Maximum expired entries per operation')
    sub.add_parser('config:cache',help='Snapshot application JSON configuration')
    sub.add_parser('config:clear',help='Remove the configuration snapshot')
    p=sub.add_parser('config:status',help='Inspect configuration cache metadata');p.add_argument('--json',action='store_true',help='Print cache metadata as JSON')
    p=sub.add_parser('env:check',help='Validate environment configuration without displaying secrets');p.add_argument('--json',action='store_true',help='Print structured findings');p.add_argument('--strict',action='store_true',help='Treat warnings as blockers')
    p=sub.add_parser('release:check',help='Check local deployment configuration')
    output=p.add_mutually_exclusive_group()
    output.add_argument('--table',action='store_true',help='Display a formatted readiness report')
    output.add_argument('--json',action='store_true',help='Print structured readiness findings')
    p.add_argument('--strict',action='store_true',help='Treat warnings as deployment blockers')
    p=sub.add_parser('backend:update',help='Preview or install account backend integrations');p.add_argument('--apply',action='store_true');p.add_argument('--estimate-space',action='store_true',help='Show estimated disk requirements before applying')
    p.add_argument('--account-services',action='store_true',help='Install authenticated access and account security APIs')
    p.add_argument('--teams',action='store_true',help='Install opt-in team environment integration')
    p.add_argument('--profile-photos',action='store_true',help='Install opt-in profile photo integration and migration')
    p.add_argument('--personal-tokens',action='store_true',help='Install opt-in personal token policy integration')
    p=sub.add_parser('backend:install-migrations',help='Preview or copy optional framework migrations')
    p.add_argument('features',nargs='+',choices=('redis-outbox','experiments','profile-photos','scoped-features','authorization','notification-inbox','notification-content','notification-preferences'))
    p.add_argument('--apply',action='store_true')
    p=sub.add_parser('backup:migrate',help='Preview or relocate legacy project backups');p.add_argument('--apply',action='store_true')
    p=sub.add_parser('backup:editor-exclude',help='Preview or configure VS Code backup exclusions');p.add_argument('--apply',action='store_true')
    p=sub.add_parser('backup:restore',help='Preview or restore saved upgrade files');p.add_argument('kind',choices=('frontend','backend'));p.add_argument('name');p.add_argument('--apply',action='store_true');p.add_argument('--allow-conflicts',action='store_true');p.add_argument('--estimate-space',action='store_true',help='Show restore storage requirements')
    p=sub.add_parser('backup:verify',help='Verify a completed backup against its checksum manifest');p.add_argument('kind',choices=('frontend','backend'));p.add_argument('name')
    p=sub.add_parser('backup:changes',help='Inspect upgrade changes and current file drift');p.add_argument('kind',choices=('frontend','backend'));p.add_argument('name')
    for command in ('backup:pin','backup:unpin'):
        p=sub.add_parser(command,help='Preview or change backup retention protection');p.add_argument('kind',choices=('frontend','backend'));p.add_argument('name');p.add_argument('--apply',action='store_true')
    p=sub.add_parser('backup:inspect-incomplete',help='Inspect interrupted upgrades without changing files');p.add_argument('kind',choices=('frontend','backend'));p.add_argument('name');p.add_argument('--json',action='store_true')
    p=sub.add_parser('backup:report',help='Report managed backup storage and health');p.add_argument('--kind',choices=('frontend','backend'));p.add_argument('--verify',action='store_true');p.add_argument('--json',action='store_true');p.add_argument('--strict',action='store_true');p.add_argument('--inspect-incomplete',action='store_true');p.add_argument('--min-verified',type=int,default=0,help='Require this many checksum-verified backups per selected kind');p.add_argument('--max-age-hours',type=int,help='Require a verified backup no older than this many hours per selected kind');p.add_argument('--min-free-bytes',type=int,help='Require minimum available bytes on selected backup filesystems');p.add_argument('--max-backup-bytes',type=int,help='Limit total logical bytes across selected snapshots')
    p=sub.add_parser('backup:list',help='List managed upgrade backups');p.add_argument('--kind',choices=('frontend','backend'))
    p=sub.add_parser('backup:prune',help='Preview or remove old completed upgrade backups');p.add_argument('--kind',choices=('frontend','backend'));p.add_argument('--keep',type=int,default=3);p.add_argument('--apply',action='store_true')
    p=sub.add_parser('frontend:update',help='Preview or update shared frontend assets with backup');p.add_argument('--apply',action='store_true');p.add_argument('--estimate-space',action='store_true',help='Show estimated disk requirements before applying')
    sub.add_parser('frontend:list', help='List built-in frontend starter kits')
    p=sub.add_parser('frontend:register',help='Register a generated resource in frontend navigation');p.add_argument('slug');p.add_argument('--label')
    for kind in [*GENERATORS,'migration','test']:
        p=sub.add_parser('make:'+kind);p.add_argument('name')
        from .cli_generators import configure
        configure(kind,p)
        p.add_argument('--json',action='store_true',help='Print generated file paths as JSON')
        p.add_argument('--dry-run',action='store_true',help='Preview generation without writing files')
        p.add_argument('--show-source',action='store_true',help='Include generated source in a dry run')
        p.add_argument('--plan-out',help='Save a reviewable generator manifest without generating source files')
    p=sub.add_parser('make:plan-review',help='Check a saved generation plan against the current project')
    p.add_argument('manifest');p.add_argument('--digest');p.add_argument('--json',action='store_true')
    p=sub.add_parser('make:plan-apply',help='Apply an exactly approved generation plan')
    p.add_argument('manifest');p.add_argument('--digest',required=True);p.add_argument('--json',action='store_true')
    for command in ['dev','serve']:
        p=sub.add_parser(command);p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8000)
        p.add_argument('--no-banner',action='store_true',help='Suppress the startup summary')
        if command=='dev':p.add_argument('--with-frontend',action='store_true')
    for command in ['route:list','migrate','migrate:status','migrate:rollback','db:seed','queue:work','queue:once','queue:stats','session:prune','auth:providers','auth:prune','key:generate','schedule:work','schedule:run','schedule:cron-run','schedule:cron-work','schedule:cron-list','about','test','build','list']:
        sub.add_parser(command)
    p=sub.choices['list'];p.add_argument('--search',help='Search command names and descriptions');p.add_argument('--namespace',help='Filter by command namespace')
    p=sub.choices['route:list'];p.add_argument('--json',action='store_true');p.add_argument('--method');p.add_argument('--path')
    p=sub.choices['migrate:status'];p.add_argument('--json',action='store_true');p.add_argument('--pending',action='store_true')
    p=sub.choices['about'];p.add_argument('--json',action='store_true',help='Output application information as JSON');p.add_argument('--only',choices=['environment','application','dependencies'],help='Show a single information section')
    for name in ('migrate','migrate:rollback'):
        sub.choices[name].add_argument('--json',action='store_true',help='Print machine-readable success summary')
    sub.choices['queue:stats'].add_argument('--table',action='store_true',help='Display a human-readable statistics table')
    for name in ('schedule:cron-list','schedule:cron-run'):
        sub.choices[name].add_argument('--table',action='store_true',help='Display a human-readable scheduler table')
    sub.choices['test'].add_argument('--summary',action='store_true',help='Add a formatted execution summary')
    p=sub.choices['db:seed'];p.add_argument('--class',dest='seeder_class')
    p=sub.add_parser('migrate:plan');p.add_argument('--rollback',action='store_true');p.add_argument('--steps',type=int)
    sub.add_parser('migrate:history')
    sub.add_parser('migrate:diff')
    sub.add_parser('migrate:check')
    p=sub.add_parser('migrate:generate');p.add_argument('name');p.add_argument('--allow-destructive',action='store_true')
    p=sub.add_parser('migrate:dump');p.add_argument('path')
    p=sub.add_parser('migrate:step');p.add_argument('steps',type=int);p.add_argument('--rollback',action='store_true')
    p=sub.add_parser('queue:retry');p.add_argument('id',type=int)
    p=sub.add_parser('queue:group');p.add_argument('group')
    p=sub.add_parser('queue:callbacks');p.add_argument('group')
    p=sub.add_parser('queue:supervise',help='Run a backlog-scaled local worker pool')
    p.add_argument('--min-workers',type=int,default=1);p.add_argument('--max-workers',type=int,default=4)
    p.add_argument('--jobs-per-worker',type=int,default=4);p.add_argument('--interval',type=int,default=5)
    p.add_argument('--down-samples',type=int,default=3);p.add_argument('--grace',type=int,default=60)
    p=sub.add_parser('queue:workers');p.add_argument('--table',action='store_true',help='Display a human-readable worker table');p.add_argument('--limit',type=int,default=100,help='Maximum workers to list (1–100)')
    p=sub.add_parser('queue:pause');p.add_argument('worker')
    p=sub.add_parser('queue:resume');p.add_argument('worker')
    p=sub.add_parser('queue:workers-prune');p.add_argument('--days',type=int,default=7)
    p=sub.add_parser('queue:history');p.add_argument('--minutes',type=int,default=60)
    p=sub.add_parser('queue:history-prune');p.add_argument('--days',type=int,default=30)
    p=sub.add_parser('queue:cancel-group');p.add_argument('group')
    p=sub.add_parser('flag:set');p.add_argument('name');p.add_argument('value',choices=['on','off'])
    p=sub.add_parser('flag:get');p.add_argument('name')
    p=sub.add_parser('queue:dispatch');p.add_argument('name');p.add_argument('--payload',default='null')
    from .cli_redis_queue import configure_redis_queue
    configure_redis_queue(sub)
    p=sub.add_parser('make:command',help='Generate a discoverable application command');p.add_argument('name');p.add_argument('--json',action='store_true',help='Print generated file paths as JSON')
    p=sub.add_parser('commands:list',help='List commands as structured JSON');p.add_argument('--namespace');p.add_argument('--search',help='Search command names and descriptions')
    p=sub.add_parser('help',help='Show help for a command');p.add_argument('name')
    p=sub.add_parser('shell',help='Open an interactive Python console inside the project')
    p=sub.add_parser('route:export',help='Export route inventory as JSON');p.add_argument('--path');p.add_argument('--method')
    p=sub.add_parser('config:get',help='Read explicitly selected public configuration keys');p.add_argument('key')
    p=sub.add_parser('db:backup-notifications-status',help='Show notification counts by lifecycle state');p.add_argument('directory');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-notifications-dead',help='Inspect exhausted notifications');p.add_argument('directory');p.add_argument('--limit',type=int,default=100);p.add_argument('--max-runs',type=int,default=5);p.add_argument('--json',action='store_true')
    for action in ('cancel','requeue'):
        p=sub.add_parser('db:backup-notifications-'+action,help='Explicit notification '+action)
        p.add_argument('directory');p.add_argument('identifier',type=int);p.add_argument('--yes',action='store_true');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-notifications-maintenance',help='Preview old terminal notifications without deletion');p.add_argument('directory');p.add_argument('--days',type=int,default=30);p.add_argument('--limit',type=int,default=100);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-notifications',help='Inspect persistent backup notification history');p.add_argument('directory');p.add_argument('--limit',type=int,default=100);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-notifications-run',help='Deliver queued backup notifications');p.add_argument('directory');p.add_argument('--limit',type=int,default=10);p.add_argument('--attempts',type=int,choices=range(1,6),default=3);p.add_argument('--retry-failed',action='store_true');p.add_argument('--max-runs',type=int,default=5);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-alerts',help='Evaluate local backup alert conditions')
    p.add_argument('directory');p.add_argument('--history-dir',required=True);p.add_argument('--max-age-hours',type=int,default=24);p.add_argument('--max-recovery-age-hours',type=int,default=168);p.add_argument('--handler',help='Explicit trusted module:function notification callback');p.add_argument('--notify',choices=('email','webhook'),action='append',default=[]);p.add_argument('--outbox');p.add_argument('--cooldown-hours',type=int,default=24);p.add_argument('--attempts',type=int,choices=range(1,6),default=3);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-history',help='Read local recovery event history');p.add_argument('directory');p.add_argument('--limit',type=int,default=100);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-health',help='Inspect backup freshness and recovery history');p.add_argument('directory');p.add_argument('--history-dir',required=True);p.add_argument('--max-age-hours',type=int,default=24);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-native-recovery-test',help='Test a trusted native backup against a disposable recovery database')
    p.add_argument('source');p.add_argument('--key-file',required=True);p.add_argument('--workspace',required=True);p.add_argument('--yes-disposable',action='store_true');p.add_argument('--json',action='store_true');p.add_argument('--history-dir')
    p=sub.add_parser('db:backup-recovery-test',help='Test recovery of an encrypted SQLite backup in isolation')
    p.add_argument('source');p.add_argument('--key-file',required=True);p.add_argument('--workspace',required=True);p.add_argument('--json',action='store_true');p.add_argument('--history-dir')
    p=sub.add_parser('db:backup-encrypted-run',help='Create an encrypted backup and authenticated manifest')
    p.add_argument('directory');p.add_argument('--key-file',required=True);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-bundle-verify',help='Authenticate an encrypted backup bundle without writing plaintext')
    p.add_argument('source');p.add_argument('--key-file',required=True);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-run',help='Run one scheduled database backup job')
    p.add_argument('directory');p.add_argument('--keep-days',type=int,default=30);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-rotate',help='Re-encrypt a backup with a different key')
    p.add_argument('source');p.add_argument('destination');p.add_argument('--old-key-file',required=True);p.add_argument('--new-key-file',required=True);p.add_argument('--stream',action='store_true');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-key',help='Generate a dedicated backup encryption key');p.add_argument('key_file');p.add_argument('--json',action='store_true')
    for action in ('encrypt','decrypt'):
        p=sub.add_parser('db:backup-'+action,help='Authenticated backup '+action)
        p.add_argument('source');p.add_argument('destination');p.add_argument('--key-file',required=True);p.add_argument('--json',action='store_true');p.add_argument('--stream',action='store_true',help='Use versioned streaming backup format')
    p=sub.add_parser('db:backup-list',help='List backup file metadata');p.add_argument('directory');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-checksum',help='Calculate or compare a SHA-256 backup digest');p.add_argument('source');p.add_argument('--expected');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-retention',help='Preview old backup files without deleting them');p.add_argument('directory');p.add_argument('--days',type=int,required=True);p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup',help='Back up the configured SQLite, PostgreSQL or MySQL database');p.add_argument('destination');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:backup-verify',help='Verify a SQLite backup');p.add_argument('source');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:restore',help='Restore SQLite backup to a new file');p.add_argument('source');p.add_argument('destination');p.add_argument('--yes',action='store_true');p.add_argument('--json',action='store_true')
    p=sub.add_parser('db:restore-native',help='Restore a trusted PostgreSQL or MySQL backup to a dedicated empty database')
    p.add_argument('source');p.add_argument('--yes',action='store_true');p.add_argument('--empty-target',action='store_true');p.add_argument('--json',action='store_true')
    for name in ('db:show','db:table'):
        p=sub.add_parser(name,help='Inspect database schema metadata')
        if name=='db:table':p.add_argument('table')
        p.add_argument('--schema',help='Select database schema')
        p.add_argument('--json',action='store_true',help='Print structured schema metadata')
    p=sub.add_parser('db:check',help='Probe the configured database');p.add_argument('--table',action='store_true',help='Display a human-readable database health report')
    p=sub.add_parser('test:run',help='Run pytest with explicit arguments');p.add_argument('--summary',action='store_true',help='Add a formatted execution summary');p.add_argument('arguments',nargs=argparse.REMAINDER)
    p=sub.add_parser('down',help='Enable maintenance mode');p.add_argument('--retry',type=int,default=60,help='Retry-After in seconds')
    p.add_argument('--duration',type=int,help='Automatically expire maintenance after this many seconds')
    sub.add_parser('up',help='Disable maintenance mode')
    sub.add_parser('maintenance:status')
    for name in ('down','up','maintenance:status'):
        sub.choices[name].add_argument('--table',action='store_true',help='Display a human-readable maintenance report')
    p=sub.add_parser('completion',help='Print static shell completion script');p.add_argument('shell',choices=['bash','zsh','fish'])
    if Path('main.py').is_file():
        sys.path.insert(0,str(Path.cwd()))
        console.discover()
        from .config_cache import Config
        for path in Config.load().get('console.providers',[]):
            module,separator,name=path.partition(':')
            if not separator or not module or not name:raise ValueError('Invalid console provider')
            console.register_providers([getattr(importlib.import_module(module),name)()])
        if set(console.commands)&set(sub.choices):parser.error('Application command conflicts with a built-in command')
        console.attach(sub)
    parser.command_table=sub
    descriptions(sub)
    for child in sub.choices.values():child.color_mode=color_mode
    args=parser.parse_args(argv);cmd=args.command
    try:
        if getattr(args,'_application_command',None) is not None:return console.execute(args._application_command,args)
        elif cmd in ('down','up','maintenance:status'):
            import json
            from .maintenance import Maintenance
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            maintenance=Maintenance()
            if cmd=='down':maintenance.down(args.retry,duration=args.duration)
            elif cmd=='up':maintenance.up()
            state=maintenance.status()
            if args.table:
                from .cli_maintenance_dashboard import show_maintenance
                show_maintenance(state,color_mode=color_mode)
            else:print(json.dumps(state))
        elif cmd=='completion':
            from .cli_shell_completion import shell_completion
            print(shell_completion(args.shell,sub.choices))
        elif cmd=='make:command':
            from .cli_generated_output import show_generated
            show_generated([generate_command(args.name)],as_json=args.json,color_mode=color_mode)
        elif cmd=='commands:list':
            import json
            from .cli_command_search import find_commands
            print(json.dumps(find_commands(command_inventory(sub),query=args.search,namespace=args.namespace)))
        elif cmd=='help':
            if args.name not in sub.choices:
                from .cli_command_search import unknown_command
                raise ValueError(unknown_command(args.name,sub.choices))
            sub.choices[args.name].print_help()
        elif cmd=='shell':
            import code
            module=project()
            code.interact(local={'app':module.app,'db':module.db})
        elif cmd=='test:run':
            arguments=args.arguments
            from .cli_test_summary import run_tests
            return run_tests(arguments[1:] if arguments and arguments[0]=='--' else arguments,summary=args.summary,color_mode=color_mode)
        elif cmd=='config:get':
            import json
            from .config_cache import Config
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            config=Config.load()
            # Only project-maintainer allowlisted keys may be printed.
            if args.key not in config.get('console.public_keys',[]):raise ValueError('Configuration key is not public')
            print(json.dumps(config.get(args.key)))
        elif cmd=='new':
            from .cli_project_summary import show_project_created
            # npm may write progress to stdout; keep JSON mode machine-readable.
            if args.json:
                from contextlib import redirect_stdout
                with redirect_stdout(sys.stderr):
                    root=new_project(args.name,args.frontend,args.install_frontend) if not args.install_frontend else new_project(args.name,args.frontend,False)
                    if args.install_frontend and (root/'frontend/package.json').is_file():
                        subprocess.run(['npm','install'],cwd=root/'frontend',check=True,stdout=sys.stderr)
            else:
                root=new_project(args.name,args.frontend,args.install_frontend)
            show_project_created(root,frontend=args.frontend,frontend_installed=args.install_frontend,as_json=args.json,color_mode=color_mode)
        elif cmd=='livewire:install':
            from .livewire_starter import install
            print('Created',install(Path.cwd()))
        elif cmd=='new:interactive':
            from .prompts import Prompts, PromptCancelled, PromptUnavailable
            from .cli_project_wizard import professional_wizard
            from .cli_project_summary import show_project_created
            def create_selected(name,kind,install):
                root=new_project(name,kind,install)
                show_project_created(root,frontend=kind,frontend_installed=install,color_mode=color_mode)
                return root
            try: root=professional_wizard(Prompts(),create_selected,FRONTENDS,color_mode=color_mode)
            except PromptCancelled: print('Project creation cancelled'); return 130
            except PromptUnavailable as exc: raise ValueError(str(exc)) from None
            if root is None: print('Project creation declined')
        elif cmd in ('format','lint','quality:check'):
            from .quality import run_quality
            try:
                return run_quality('check' if cmd=='quality:check' else cmd,paths=args.paths,
                                   check=getattr(args,'check',False),fix=getattr(args,'fix',False),timeout=args.timeout)
            except subprocess.TimeoutExpired:
                print("Quality command timed out",file=sys.stderr)
                return 124
        elif cmd=='docker:init':
            from .docker_dev import install
            print('Created',install(Path.cwd(),args.wheel,database=args.database,port=args.port,frontend=args.frontend,frontend_port=args.frontend_port,mailpit=args.mailpit,mail_port=args.mail_port))
        elif cmd.startswith('docker:'):
            if cmd=='docker:status' and (args.table or args.json):
                from .cli_docker_dashboard import docker_status
                return docker_status(Path.cwd(),as_json=args.json,color_mode=color_mode)
            from .docker_dev import run
            arguments=getattr(args,'arguments',[])
            if arguments and arguments[0]=='--':arguments=arguments[1:]
            return run(Path.cwd(),cmd[7:],arguments=arguments)
        elif cmd=='frontend':
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            frontend(Path.cwd(),args.kind,args.install); print('Frontend setup generated')
        elif cmd=='passkeys:install':
            from .passkey_client import install
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            print('Created',install(Path.cwd()))
        elif cmd=='components:live-install':
            from .reactive_client import install_live
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            print('Created',install_live(Path.cwd()))
        elif cmd=='components:install':
            from .reactive_client import install
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            print('Created',install(Path.cwd()))
        elif cmd=='inertia:install':
            from .inertia_starter import install
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            print('Created',install(Path.cwd(),args.frontend))
        elif cmd=='inertia:build':
            return subprocess.call(['npm','run','build'],cwd='inertia-demo')
        elif cmd=='backend:install-migrations':
            from .backend_optional_migrations import install_optional_migrations
            result=install_optional_migrations(Path.cwd(),args.features,apply=args.apply)
            for name in result['changed']: print(name)
            print(f"{len(result['changed'])} migration files")
            if not args.apply: print('Preview only. Repeat with --apply to copy files.')
            print('Review the database schema separately before running migrate.')
        elif cmd=='backend:update':
            from .backend_update import update_backend
            result=update_backend(Path.cwd(),apply=args.apply,account_services=args.account_services,teams=args.teams,profile_photos=args.profile_photos,personal_tokens=args.personal_tokens,estimate_space=args.estimate_space)
            for name in result['changed']: print(name)
            print(f"{len(result['changed'])} changed files")
            if args.estimate_space:
                for row in result.get('disk_space',[]):
                    print('Disk capacity:',row['path'])
                    print('Required bytes:',row['required_bytes'],'Free bytes:',row['free_bytes'],'Headroom bytes:',row['headroom_bytes'])
                    print('Breakdown:',', '.join(f'{key}={value}' for key,value in row['breakdown'].items()))
                if not result.get('disk_space'): print('No upgrade storage required.')
            if result['backup']: print('Backup:',result['backup'])
            if result.get('pruned'): print('Old backups removed:',len(result['pruned']))
            if result.get('retention_warning'): print('Backup cleanup warning:',result['retention_warning'])
            if not args.apply: print('Preview only. Run backend:update --apply to update.')
        elif cmd=='backup:migrate':
            from .upgrade_backups import migrate_legacy_backups
            for row in migrate_legacy_backups(Path.cwd(),apply=args.apply): print(row['source'],'->',row['destination'])
            if not args.apply: print('Preview only; repeat with --apply to move backups.')
        elif cmd=='backup:editor-exclude':
            from .upgrade_backups import configure_editor_exclusions
            changed=configure_editor_exclusions(Path.cwd(),apply=args.apply)
            print('Editor exclusions '+('updated' if args.apply else 'would change') if changed else 'Editor exclusions already configured')
        elif cmd=='backup:restore':
            from .upgrade_backups import restore_backup
            result=restore_backup(Path.cwd(),args.kind,args.name,apply=args.apply,allow_conflicts=args.allow_conflicts,estimate_space=args.estimate_space)
            for name in result['changed']: print(name)
            for name in result['conflicts']: print('Conflict:',name)
            if not result['has_change_inventory']: print('Warning: no original change inventory; newer edits cannot be checked.')
            if args.estimate_space:
                for row in result.get('disk_space',[]):
                    print('Disk capacity:',row['path'])
                    print('Required bytes:',row['required_bytes'],'Free bytes:',row['free_bytes'],'Headroom bytes:',row['headroom_bytes'])
                    print('Breakdown:',', '.join(f'{key}={value}' for key,value in row['breakdown'].items()))
                if not result.get('disk_space'):print('No restore storage required.')
            if result['backup']: print('Safety backup:',result['backup'])
            if not args.apply: print('Preview only; repeat with --apply to restore saved files.')
            print('Database migrations are not reversed by this command.')
        elif cmd=='backup:verify':
            from .upgrade_backups import verify_backup
            result=verify_backup(Path.cwd(),args.kind,args.name)
            print('Integrity:',result['status'],'Files:',result['files'])
            if result['status']!='verified': raise ValueError('Snapshot has no integrity manifest')
        elif cmd=='backup:changes':
            from .upgrade_backups import backup_changes
            rows=backup_changes(Path.cwd(),args.kind,args.name)
            for row in rows: print(row['operation'],row['state'],row['path'])
            if not rows: print('No recorded upgrade changes')
        elif cmd in ('backup:pin','backup:unpin'):
            from .upgrade_backups import set_backup_pin
            result=set_backup_pin(Path.cwd(),args.kind,args.name,pinned=cmd=='backup:pin',apply=args.apply)
            print(result['name'], 'pinned' if result['pinned'] else 'unpinned')
            if not args.apply and result['changed']: print('Preview only; repeat with --apply to change protection.')
        elif cmd=='backup:inspect-incomplete':
            from .upgrade_backups import inspect_interrupted_upgrade
            result=inspect_interrupted_upgrade(Path.cwd(),args.kind,args.name)
            if args.json:
                import json
                print(json.dumps(result,indent=2))
            else:
                print(result['status'], '(unverified inventory; manual review required)')
                for row in result['changes']: print(row['state'],row['path'],'original copy matches:',row['original_copy_matches'])
                if 'summary' in result:
                    summary=result['summary']
                    print('Recovery files:',summary['total'])
                    print('States:',', '.join(f'{key}={value}' for key,value in summary['states'].items()))
                    print('Missing or invalid original copies:',summary['missing_or_invalid_original_copies'])
        elif cmd=='backup:report':
            from .upgrade_backups import backup_report
            result=backup_report(Path.cwd(),args.kind,verify=args.verify or args.strict,inspect_incomplete=args.inspect_incomplete,min_verified=args.min_verified,max_age_hours=args.max_age_hours,min_free_bytes=args.min_free_bytes,max_backup_bytes=args.max_backup_bytes)
            if args.json:
                import json
                print(json.dumps(result,indent=2))
            else:
                for row in result['backups']:
                    print(row['name'],row['bytes'],'bytes',row['integrity'],'pinned' if row['pinned'] else 'unpinned')
                    if row['error']: print('  Error:',row['error'])
                    if row.get('recovery'):
                        print('  Recovery:',row['recovery']['status'])
                        if row['recovery'].get('error'): print('  Recovery error:',row['recovery']['error'])
                for kind,summary in result['summary'].items(): print(kind,summary)
                print('Known backup bytes:',result['known_bytes'],'Disk free bytes:',result['disk_free_bytes'])
                if result['healthy'] is not None: print('Health:', 'healthy' if result['healthy'] else 'review required')
                for issue in result['issues']:
                    if issue['reason']=='insufficient-verified-backups': print('Minimum not met:',issue['kind'],issue['actual'],'of',issue['required'])
                    if issue['reason']=='no-fresh-verified-backup': print('Freshness not met:',issue['kind'],'maximum hours:',issue['maximum_age_hours'],'newest:',issue['newest_age_hours'])
                    if issue['reason']=='future-completion-timestamp': print('Future completion timestamp:',issue['kind'],issue['name'])
                    if issue['reason']=='insufficient-free-space': print('Storage minimum not met:',issue['kind'],issue['actual'],'of',issue['required'],'bytes')
                    if issue['reason']=='storage-capacity-unavailable': print('Storage capacity unavailable:',issue['kind'],issue['error'])
                if result['storage_policy_passed'] is not None: print('Storage policy:', 'passed' if result['storage_policy_passed'] else 'failed')
                if result['backup_budget'] is not None:
                    budget=result['backup_budget']
                    print('Backup budget:',budget['known_bytes'],'of',budget['maximum_bytes'],'bytes; unknown snapshots:',budget['unknown_snapshots'],'passed:',budget['passed'])
            if result['backup_budget'] is not None and not result['backup_budget']['passed']: return 1
            if result['storage_policy_passed'] is False: return 1
            if (args.strict or args.min_verified>0 or args.max_age_hours is not None) and not result['healthy']: return 1
        elif cmd=='backup:list':
            from .upgrade_backups import list_backups
            for row in list_backups(Path.cwd(),args.kind): print(row['kind'], 'complete' if row['completed'] else 'incomplete', 'pinned' if row['pinned'] else 'unpinned', row['path'])
        elif cmd=='backup:prune':
            from .upgrade_backups import prune_backups
            paths=prune_backups(Path.cwd(),keep=args.keep,kind=args.kind,apply=args.apply)
            for path in paths: print(path)
            print(f'{len(paths)} backups '+('removed' if args.apply else 'eligible for removal; repeat with --apply'))
        elif cmd=='frontend:update':
            from .frontend_update import update_frontend
            result=update_frontend(Path.cwd(),apply=args.apply,estimate_space=args.estimate_space)
            for name in result['changed']: print(name)
            print(f"{len(result['changed'])} changed assets")
            if args.estimate_space:
                for row in result.get('disk_space',[]):
                    print('Disk capacity:',row['path'])
                    print('Required bytes:',row['required_bytes'],'Free bytes:',row['free_bytes'],'Headroom bytes:',row['headroom_bytes'])
                    print('Breakdown:',', '.join(f'{key}={value}' for key,value in row['breakdown'].items()))
                if not result.get('disk_space'): print('No upgrade storage required.')
            if result['backup']: print('Backup:',result['backup'])
            if result.get('pruned'): print('Old backups removed:',len(result['pruned']))
            if result.get('retention_warning'): print('Backup cleanup warning:',result['retention_warning'])
            if not args.apply: print('Preview only. Run frontend:update --apply to update.')
        elif cmd=='frontend:register':
            from .frontend_resource_registration import register_frontend_resource
            changed=register_frontend_resource(Path.cwd(),args.slug,args.label)
            print('Resource registered' if changed else 'Resource already registered')
            print('Backend route authorization and scope must be configured separately.')
        elif cmd=='frontend:list':
            for kind in FRONTENDS: print(kind, '- backend integration' if kind=='spring-boot' else '- built-in starter')
        elif cmd=='make:plan-review':
            from .cli_generator_manifest import load_generation_manifest, manifest_report
            from .cli_generator_preview import show_generator_preview
            result=manifest_report(load_generation_manifest(args.manifest),root=Path.cwd(),expected_digest=args.digest)
            show_generator_preview(result,as_json=args.json)
            if not args.json:print('Plan digest: '+result['digest'])
            return 0 if result['ready'] else 1
        elif cmd=='make:plan-apply':
            from .cli_generator_manifest import load_generation_manifest, apply_generation_manifest
            from .cli_generated_output import show_generated
            created=apply_generation_manifest(load_generation_manifest(args.manifest),root=Path.cwd(),expected_digest=args.digest)
            show_generated(created,as_json=args.json,color_mode=color_mode)
        elif cmd.startswith('make:'):
            if args.plan_out:
                if args.show_source and not args.dry_run:raise ValueError('--show-source requires --dry-run')
                from .cli_generator_manifest import generation_manifest, save_generation_manifest, manifest_report
                from .cli_generator_preview import generator_preview, show_generator_preview
                report=generator_preview(cmd[5:],args,root=Path.cwd(),show_source=True)
                value=generation_manifest({row['path']:row['source'] for row in report['files']},root=Path.cwd())
                if not report['ready']:raise ValueError('Resolve generation conflicts before exporting a plan')
                save_generation_manifest(value,args.plan_out,root=Path.cwd())
                result=manifest_report(value,root=Path.cwd())
                result['manifest']=str(args.plan_out)
                if args.show_source:
                    for row,source in zip(result['files'],value['files']):row['source']=source['source']
                show_generator_preview(result,as_json=args.json)
                if not args.json:print('Plan digest: '+result['digest'])
                return 0
            if args.show_source and not args.dry_run: raise ValueError('--show-source requires --dry-run')
            if args.dry_run:
                from .cli_generator_preview import generator_preview, show_generator_preview
                plan=generator_preview(cmd[5:],args,root=Path.cwd(),show_source=args.show_source)
                show_generator_preview(plan,as_json=args.json)
                return 0 if plan['ready'] else 1
            from .cli_generators import generate_advanced
            created=generate_advanced(cmd[5:],args)
            from .cli_generated_output import show_generated
            if created is None: created=[generate(cmd[5:],args.name)]
            show_generated(created,as_json=args.json,color_mode=color_mode)
        elif cmd=='list':
            if args.search is None and args.namespace is None:parser.print_help()
            else:
                from .cli_command_search import find_commands, show_matches
                show_matches(find_commands(command_inventory(sub),query=args.search,namespace=args.namespace),color_mode=color_mode)
        elif cmd=='env:check':
            from .cli_environment_check import show_environment_report
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            return show_environment_report(Path.cwd(),as_json=args.json,strict=args.strict,color_mode=color_mode)
        elif cmd in ('db:backup-notifications-status','db:backup-notifications-dead','db:backup-notifications-cancel','db:backup-notifications-requeue','db:backup-notifications-maintenance'):
            from .cli_backup_outbox import show_outbox
            from .cli_backup_outbox_lifecycle import queue_status, dead_letters, transition, maintenance_preview
            if cmd.endswith('-status'):result=queue_status(args.directory)
            elif cmd.endswith('-dead'):result=dead_letters(args.directory,limit=args.limit,max_runs=args.max_runs)
            elif cmd.endswith('-maintenance'):result=maintenance_preview(args.directory,days=args.days,limit=args.limit)
            else:result=transition(args.directory,args.identifier,cmd.rsplit('-',1)[-1],confirmed=args.yes)
            if cmd.endswith('-status'):
                import json
                if args.json:print(json.dumps(result))
                else:
                    for row in result:print(row['status']+': '+str(row['count']))
                return 0
            return show_outbox(result,as_json=args.json)
        elif cmd in ('db:backup-notifications','db:backup-notifications-run'):
            from .cli_backup_outbox import history, process, show_outbox
            result=history(args.directory,limit=args.limit) if cmd=='db:backup-notifications' else process(args.directory,limit=args.limit,attempts=args.attempts,retry_failed=args.retry_failed,max_runs=args.max_runs)
            return show_outbox(result,as_json=args.json)
        elif cmd=='db:backup-alerts':
            from .cli_backup_alerts import show_alerts
            return show_alerts(args.directory,args.history_dir,max_age_hours=args.max_age_hours,max_recovery_age_hours=args.max_recovery_age_hours,handler=args.handler,as_json=args.json,channels=args.notify,attempts=args.attempts,outbox=args.outbox,cooldown_hours=args.cooldown_hours)
        elif cmd in ('db:backup-history','db:backup-health'):
            from .cli_backup_monitor import history, health, show_report
            result=history(args.directory,limit=args.limit) if cmd=='db:backup-history' else health(args.directory,args.history_dir,max_age_hours=args.max_age_hours)
            return show_report(result,as_json=args.json)
        elif cmd=='db:backup-native-recovery-test':
            from .config import Settings
            from sqlalchemy.engine import make_url
            from .cli_native_recovery import show_native_drill
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            application=make_url(Settings.load().database_url)
            recovery_url=os.environ.get('PYWEB_RECOVERY_DATABASE_URL')
            if not recovery_url:raise ValueError('Set PYWEB_RECOVERY_DATABASE_URL to a disposable recovery database')
            if args.history_dir:
                from .cli_backup_monitor import record_event, show_report
                from .cli_native_recovery import native_recovery_drill
                result=record_event(args.history_dir,'native_recovery',lambda:native_recovery_drill(args.source,args.key_file,args.workspace,make_url(recovery_url),application,confirmed=args.yes_disposable))
                return show_report(result,as_json=args.json)
            return show_native_drill(args.source,args.key_file,args.workspace,make_url(recovery_url),application,confirmed=args.yes_disposable,as_json=args.json)
        elif cmd=='db:backup-recovery-test':
            from .cli_recovery_drill import show_drill
            if args.history_dir:
                from .cli_backup_monitor import record_event, show_report
                from .cli_recovery_drill import recovery_drill
                result=record_event(args.history_dir,'sqlite_recovery',lambda:recovery_drill(args.source,args.key_file,args.workspace))
                show_report(result,as_json=args.json)
                return 0 if result['passed'] else 1
            return show_drill(args.source,args.key_file,args.workspace,as_json=args.json)
        elif cmd=='db:backup-encrypted-run':
            from .config import Settings
            from sqlalchemy.engine import make_url
            from .cli_backup_bundle import encrypted_job, show_result
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            return show_result(encrypted_job(make_url(Settings.load().database_url),args.directory,args.key_file),as_json=args.json)
        elif cmd=='db:backup-bundle-verify':
            from .cli_backup_bundle import verify_bundle, show_result
            return show_result(verify_bundle(args.source,args.key_file),as_json=args.json)
        elif cmd=='db:backup-run':
            from .config import Settings
            from sqlalchemy.engine import make_url
            from .cli_backup_job import show_job
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            return show_job(make_url(Settings.load().database_url),args.directory,keep_days=args.keep_days,as_json=args.json)
        elif cmd=='db:backup-rotate':
            from .cli_backup_rotation import show_rotation
            return show_rotation(args.source,args.destination,args.old_key_file,args.new_key_file,streaming=args.stream,as_json=args.json)
        elif cmd in ('db:backup-key','db:backup-encrypt','db:backup-decrypt'):
            from .cli_backup_crypto import run_crypto
            return run_crypto(cmd.removeprefix('db:backup-'),source=getattr(args,'source',None),destination=getattr(args,'destination',None),key_file=args.key_file,as_json=args.json,streaming=getattr(args,'stream',False))
        elif cmd in ('db:backup-list','db:backup-retention'):
            from .cli_backup_inventory import show_inventory
            return show_inventory(args.directory,older_than=getattr(args,'days',None),as_json=args.json,color_mode=color_mode)
        elif cmd=='db:backup-checksum':
            from .cli_backup_inventory import show_checksum
            return show_checksum(args.source,expected=args.expected,as_json=args.json)
        elif cmd=='db:restore-native':
            from .config import Settings
            from sqlalchemy.engine import make_url
            from .cli_native_backup import native_restore, show_native_result
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            return show_native_result(native_restore(make_url(Settings.load().database_url),args.source,confirmed=args.yes,empty_target=args.empty_target),as_json=args.json)
        elif cmd in ('db:backup','db:backup-verify','db:restore'):
            from .cli_database_backup import configured_sqlite_file, run_backup_command
            if cmd=='db:backup':
                from .config import Settings
                from sqlalchemy.engine import make_url
                if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
                url=make_url(Settings.load().database_url)
                if url.get_backend_name() in ('postgresql','mysql'):
                    from .cli_native_backup import native_backup, show_native_result
                    return show_native_result(native_backup(url,args.destination),as_json=args.json)
                source=configured_sqlite_file(url)
            else:source=args.source
            return run_backup_command({'db:backup':'backup','db:backup-verify':'verify','db:restore':'restore'}[cmd],source=source,destination=getattr(args,'destination',None),confirmed=getattr(args,'yes',False),as_json=args.json)
        elif cmd=='config:status':
            from .cli_config_status import show_cache_status
            if not Path('main.py').is_file():raise ValueError('Run inside a PyWeb project')
            return show_cache_status(Path.cwd(),as_json=args.json,color_mode=color_mode)
        elif cmd in ('config:cache','config:clear'):
            from .config_cache import Config
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            if cmd=='config:cache': Config.build(); print('Configuration cached')
            else: Config.clear(); print('Configuration cache cleared')
        elif cmd=='release:check':
            from .release import checks
            issues=checks()
            if args.table or args.json:
                from .cli_release_dashboard import show_release_report
                return show_release_report(issues,strict=args.strict,as_json=args.json,color_mode=color_mode)
            for issue in issues: print(issue['level'].upper(), issue['code'], issue['message'])
            if not issues: print('No configuration issues detected; independent review still required')
            return int(any(i['level']=='error' or (args.strict and i['level']=='warning') for i in issues))
        elif cmd=='about':
            from .cli_about import show_about
            show_about(Path.cwd(),__version__,section=args.only,as_json=args.json,color_mode=color_mode)
        elif cmd=='key:generate':
            from .security import Encryption
            p=Path('.env')
            if not Path('main.py').is_file() or not p.is_file(): raise ValueError('Run inside a PyWeb project')
            from .cli_application_key import generate_application_key
            generate_application_key(p,Encryption.key)
            print('Application key generated')
        elif cmd=='test':
            from .cli_test_summary import run_tests
            return run_tests(summary=args.summary,color_mode=color_mode)
        elif cmd=='build':
            if not Path('frontend/package.json').is_file(): raise ValueError('No npm frontend found')
            return subprocess.call(['npm','run','build'],cwd='frontend')
        elif cmd in ('dev','serve'):
            if not Path('main.py').is_file(): raise ValueError('Run inside a PyWeb project')
            import uvicorn
            process=None
            if getattr(args,'with_frontend',False):
                if not Path('frontend/package.json').is_file(): raise ValueError('No npm frontend found. Run pyweb frontend angular (or next or nuxt) first.')
                if not Path('frontend/node_modules').is_dir(): raise ValueError('Frontend dependencies missing. Run: cd frontend && npm install --progress && cd ..; then retry pyweb dev --with-frontend')
                from .frontend_update import prepare_frontend_start
                repair=prepare_frontend_start(Path.cwd())
                if repair["changed"]:
                    print(f"Repaired {len(repair['changed'])} frontend assets/config files",flush=True)
                    if repair["backup"]:print("Backup:",repair["backup"],flush=True)
                from .cli_server_display import server_url
                env={**os.environ,'PYWEB_API_URL':server_url(args.host,args.port)}
                process=subprocess.Popen(['npm','run','dev'],cwd='frontend',env=env,start_new_session=True)
            try:
                if not args.no_banner:
                    from .cli_server_display import show_server_start
                    show_server_start(args.host,args.port,reload=cmd=='dev',frontend=getattr(args,'with_frontend',False),color_mode=color_mode)
                uvicorn.run('main:app',host=args.host,port=args.port,reload=cmd=='dev')
            finally:
                if process is not None:
                    _stop_frontend(process)
        else:
            app=project()
            if cmd in ('db:show','db:table'):
                from .cli_schema_inspection import show_schema
                return show_schema(app.db.engine,schema=args.schema,table=getattr(args,'table',None),as_json=args.json,color_mode=color_mode)
            elif cmd=='db:check':
                from .database_health import health_report
                import json
                result=health_report(app.db.engine)
                if args.table:
                    from .cli_database_dashboard import show_database_health
                    return show_database_health(result,color_mode=color_mode)
                print(json.dumps(result))
                return 0 if result['connection']['ok'] else 1
            elif cmd=='route:export':
                from .route_inventory import routes
                import json
                rows=[{'methods':method,'path':path,'name':name} for method,path,name in routes(app.app) if (not args.path or args.path in path) and (not args.method or args.method.upper() in method.split(','))]
                print(json.dumps(rows))
            elif cmd in ('cache:status','cache:clear','cache:prune'):
                from .cli_cache_management import cache_operation
                return cache_operation(app.db,cmd.split(':',1)[1],namespace=args.namespace,confirmed=getattr(args,'yes',False),limit=getattr(args,'limit',500),as_json=args.json,color_mode=color_mode)
            elif cmd=='platform:prune':
                from .distributed import DatabaseCache, Leases, BroadcastBus, SharedRateLimiter
                print('cache',DatabaseCache(app.db).prune(),'leases',Leases(app.db).prune(),'broadcasts',BroadcastBus(app.db).prune(),'rate_windows',SharedRateLimiter(app.db).prune())
            elif cmd=='components:uploads-prune':
                from .live_advanced import TemporaryFile
                from sqlalchemy import delete
                with app.db.transaction() as session:
                    count=session.execute(delete(TemporaryFile).where(TemporaryFile.expires<=int(time.time()))).rowcount
                print('Deleted',count,'expired component uploads')
            elif cmd=='components:prune':
                from .live_components import Instance
                from sqlalchemy import delete
                with app.db.transaction() as session:
                    count=session.execute(delete(Instance).where(Instance.expires<=int(time.time()))).rowcount
                print('Deleted',count,'expired component instances')
            elif cmd=='watchers:prune':
                from .watchers import prune
                print('Deleted',prune(app.db,args.days),'watcher records')
            elif cmd=='diagnostics:prune':
                from .request_diagnostics import prune
                print('Deleted',prune(app.db,args.days),'request records')
            elif cmd=='route:list':
                from .route_inventory import routes
                from .cli_tables import show_records, route_records
                show_records("Application routes",("Method","URI","Name"),route_records(routes(app.app),method=args.method,path=args.path),as_json=args.json,color_mode=color_mode)
            elif cmd.startswith('migrate'):
                from .migrations import Migrator
                m=Migrator(app.db)
                if cmd in ('migrate:diff','migrate:check','migrate:generate','migrate:dump'):
                    import json
                    from .database import Model
                    from .migration_generator import MigrationGenerator
                    generator=MigrationGenerator(m,Model.metadata)
                    if cmd=='migrate:diff':print(json.dumps(generator.changes()))
                    elif cmd=='migrate:check':
                        changed=generator.drift()
                        print('Schema drift detected' if changed else 'No managed schema drift')
                        return int(changed)
                    elif cmd=='migrate:generate':print(generator.generate(args.name,allow_destructive=args.allow_destructive) or 'No changes')
                    else:print(generator.dump(args.path))
                elif cmd=='migrate:plan':
                    import json
                    print(json.dumps(m.plan(rollback=args.rollback,steps=args.steps)))
                elif cmd=='migrate:history':
                    import json
                    print(json.dumps(m.history()))
                elif cmd=='migrate:step':
                    import json
                    print(json.dumps(m.rollback_steps(args.steps) if args.rollback else m.upgrade(args.steps)))
                elif cmd=='migrate':
                    from .cli_migration_progress import run_migration
                    run_migration(m.upgrade,as_json=args.json,color_mode=color_mode)
                elif cmd=='migrate:rollback':
                    from .cli_migration_progress import run_migration
                    run_migration(m.rollback_steps,rollback=True,as_json=args.json,color_mode=color_mode)
                else:
                    from .cli_tables import show_records, migration_records
                    show_records("Database migrations",("Migration","Status"),migration_records(m.status(),pending=args.pending),as_json=args.json,color_mode=color_mode)
            elif cmd=='db:seed':
                if args.seeder_class:
                    from .cli_generators import run_seeder
                    print('Seeded',run_seeder(app.db,args.seeder_class),'records')
                else: importlib.import_module('database.seeders').run(app.db)
            elif cmd=='queue:stats':
                import json
                result=app.queue.stats()
                if args.table:
                    from .cli_queue_dashboard import stats_table
                    stats_table(result,color_mode=color_mode)
                else:print(json.dumps(result,sort_keys=True))
            elif cmd=='queue:group':
                import json
                result=app.queue.group_status(args.group)
                if result is None: raise ValueError('Job group not found')
                print(json.dumps(result,sort_keys=True))
            elif cmd in ('queue:workers','queue:pause','queue:resume','queue:workers-prune'):
                import json
                from .queue_supervision import WorkerRegistry
                registry=WorkerRegistry(app.db)
                if cmd=='queue:workers':
                    result=registry.listing(limit=args.limit)
                    if args.table:
                        from .cli_queue_dashboard import workers_table
                        workers_table(result,color_mode=color_mode)
                    else:print(json.dumps(result,sort_keys=True))
                elif cmd=='queue:workers-prune':print('Deleted',registry.prune(args.days),'worker registrations')
                elif not registry.pause(args.worker,cmd=='queue:pause'):raise ValueError('Worker not available')
                else:print('Worker control requested')
            elif cmd in ('queue:history','queue:history-prune'):
                import json
                from .queue_history import history,prune
                if cmd=='queue:history':print(json.dumps(history(app.db,args.minutes),sort_keys=True))
                else:print('Deleted',prune(app.db,args.days),'attempt records')
            elif cmd=='queue:callbacks':
                import json
                if app.queue.group_status(args.group) is None: raise ValueError('Job group not found')
                print(json.dumps(app.queue.group_callbacks(args.group),sort_keys=True))
            elif cmd=='queue:cancel-group':
                print('Cancelled',app.queue.cancel_group(args.group),'jobs')
            elif cmd=='queue:retry':
                if not app.queue.retry(args.id): raise ValueError('Failed job not found')
                print('Job queued')
            elif cmd=='session:prune': print(app.auth.sessions.prune())
            elif cmd=='auth:providers':
                for name in ('google','github'):
                    keys=[os.getenv(name.upper()+'_OAUTH_'+part) for part in ('CLIENT_ID','CLIENT_SECRET','CALLBACK')]
                    print(name, 'enabled' if all(keys) else 'disabled')
            elif cmd=='auth:prune':
                from sqlalchemy import delete
                from .social import SocialAttempt
                from .accounts import AccountAction
                from .auth import Token
                from .oauth import OAuthGrant
                from .passkeys import Ceremony
                with app.db.transaction() as session:
                    now=int(time.time())
                    for model in (SocialAttempt,AccountAction,Token,OAuthGrant,Ceremony):
                        count=session.execute(delete(model).where(model.expires<=now)).rowcount
                        print(model.__tablename__,count)
                print('browser_sessions',app.auth.sessions.prune())
            elif cmd in ('flag:set','flag:get'):
                from .advanced import Flags
                flags=Flags(app.db)
                if cmd=='flag:set': flags.set(args.name,args.value=='on')
                else: print('on' if flags.active(args.name) else 'off')
            elif cmd=='queue:supervise':
                from .queue_pool import Pool,PoolConfig
                if not app.queue.supervision_enabled:raise ValueError('Enable queue supervision first')
                config=PoolConfig(args.min_workers,args.max_workers,args.jobs_per_worker,args.interval,args.down_samples,args.grace)
                Pool(app.db,Path.cwd(),config).run()
            elif cmd.startswith('queue:redis-'):
                from .cli_redis_queue import run_redis_queue
                return run_redis_queue(app,args)
            elif cmd=='queue:work': app.queue.work()
            elif cmd=='queue:once': print('Processed' if app.queue.once() else 'No pending jobs')
            elif cmd=='queue:dispatch':
                import json
                print(app.queue.dispatch(args.name,json.loads(args.payload)))
            elif cmd.startswith('schedule:cron-'):
                import json
                module=importlib.import_module('app.schedule')
                scheduler=getattr(module,'cron_scheduler',None)
                if scheduler is None:raise ValueError('Configure cron_scheduler in app/schedule.py')
                scheduler.watchers=getattr(app,'watchers',None)
                if cmd=='schedule:cron-work':scheduler.work()
                elif cmd=='schedule:cron-list':
                    tasks=scheduler.describe()
                    if args.table:
                        from .cli_scheduler_dashboard import schedule_inventory
                        schedule_inventory(tasks,color_mode=color_mode)
                    else:print(json.dumps(tasks,sort_keys=True))
                else:
                    from .cli_scheduler_dashboard import execution_exit_code
                    results=scheduler.tick()
                    if args.table:
                        from .cli_scheduler_dashboard import schedule_results
                        schedule_results(results,color_mode=color_mode)
                    else:print(json.dumps(results,sort_keys=True))
                    return execution_exit_code(results)
            elif cmd.startswith('schedule:'):
                scheduler=importlib.import_module('app.schedule').scheduler
                scheduler.watchers=getattr(app,'watchers',None)
                if cmd=='schedule:work':scheduler.work()
                else:scheduler.tick()
        return 0
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        if args.command.startswith('migrate'):
            if args.debug:raise
            from .migration_console import migration_failure
            print(migration_failure(exc),file=sys.stderr)
            return 1
        parser.error(str(exc))
    except KeyboardInterrupt: return 130
    except Exception as exc:
        if not args.command.startswith('migrate') or args.debug:raise
        from .migration_console import migration_failure
        print(migration_failure(exc),file=sys.stderr)
        return 1
if __name__=='__main__': raise SystemExit(main())
