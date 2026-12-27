"""Execute trusted, explicitly configured deployment commands over OpenSSH."""
from dataclasses import dataclass
import re
import shlex
import subprocess

@dataclass(frozen=True)
class Host:
    hostname: str
    user: str
    port: int = 22

    def __post_init__(self):
        if not isinstance(self.hostname, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", self.hostname):
            raise ValueError("Invalid SSH hostname")
        if not isinstance(self.user, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,31}", self.user):
            raise ValueError("Invalid SSH username")
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("Invalid SSH port")

@dataclass(frozen=True)
class Task:
    name: str
    argv: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", self.name):
            raise ValueError("Invalid task name")
        if not isinstance(self.argv, tuple) or not self.argv or len(self.argv) > 64 or any(
            not isinstance(arg, str) or not arg or len(arg) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in arg)
            for arg in self.argv):
            raise ValueError("Invalid command arguments")

class Deployment:
    def __init__(self, hosts, tasks):
        self.hosts, self.tasks = dict(hosts), {}
        if not 1 <= len(self.hosts) <= 32 or any(not isinstance(h, Host) for h in self.hosts.values()):
            raise ValueError("Invalid host inventory")
        for task in tasks:
            if not isinstance(task, Task) or task.name in self.tasks or len(self.tasks) >= 100:
                raise ValueError("Invalid or duplicate task")
            self.tasks[task.name] = task

    def command(self, host, task):
        target, operation = self.hosts[host], self.tasks[task]
        return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                "-o", "ForwardAgent=no", "-o", "ConnectTimeout=15", "-p", str(target.port),
                target.user + "@" + target.hostname, shlex.join(operation.argv)]

    def run(self, host, tasks, *, timeout=300, dry_run=False, runner=subprocess.run):
        if type(timeout) is not int or not 1 <= timeout <= 3600 or type(dry_run) is not bool:
            raise ValueError("Invalid deployment options")
        if isinstance(tasks, (str, bytes)):
            raise ValueError("Expected task sequence, not text")
        from itertools import islice
        names = tuple(islice(iter(tasks), 101))
        if not 1 <= len(names) <= 100:
            raise ValueError("Invalid task sequence")
        commands = [self.command(host, task) for task in names]
        if dry_run:
            return commands
        completed = []
        for name, command in zip(names, commands):
            result = runner(command, shell=False, check=True, timeout=timeout)
            if result.returncode != 0:
                raise subprocess.CalledProcessError(result.returncode, command)
            completed.append((name, result.returncode))
        return completed

    def host_names(self):
        return tuple(self.hosts)

    def task_names(self):
        return tuple(self.tasks)

    def select_hosts(self,names):
        if not isinstance(names,(tuple,list)) or not names or len(names)>32 or len(set(names))!=len(names):raise ValueError('Invalid host selection')
        return {name:self.hosts[name] for name in names}

    def select_tasks(self,names):
        if not isinstance(names,(tuple,list)) or not names or len(names)>100:raise ValueError('Invalid task sequence')
        return tuple(self.tasks[name] for name in names)

    def plan(self,hosts,tasks):
        selected=self.select_hosts(hosts)
        operations=self.select_tasks(tasks)
        return tuple((host,task.name,self.command(host,task.name)) for host in selected for task in operations)

    def plan_digest(self,hosts,tasks):
        import hashlib,json
        return hashlib.sha256(json.dumps(self.plan(hosts,tasks),separators=(',',':')).encode()).hexdigest()

    def verify_plan(self,hosts,tasks,expected):
        import hmac
        if not isinstance(expected,str) or not hmac.compare_digest(self.plan_digest(hosts,tasks),expected):raise ValueError('Deployment plan changed')
        return self.plan(hosts,tasks)

    def run_confirmed(self,hosts,tasks,*,expected,timeout=300,runner=subprocess.run):
        plan=self.verify_plan(hosts,tasks,expected)
        if type(timeout) is not int or not 1<=timeout<=3600:raise ValueError('Invalid timeout')
        completed=[]
        for host,task,command in plan:
            result=runner(command,shell=False,check=True,timeout=timeout)
            if result.returncode != 0:
                raise subprocess.CalledProcessError(result.returncode, command)
            completed.append((host,task,result.returncode))
        return tuple(completed)

    def with_task(self,task):
        if not isinstance(task,Task):raise TypeError('Expected task')
        return Deployment(self.hosts,[*self.tasks.values(),task])

    def without_task(self,name):
        if name not in self.tasks:raise KeyError(name)
        return Deployment(self.hosts,[t for k,t in self.tasks.items() if k!=name])

    def group_deployment(self, groups):
        """Create a reviewed host-group orchestration service."""
        from .envoy_group_orchestration import GroupDeployment
        return GroupDeployment(self, groups)
