"""Orchestrate explicitly configured Envoy commands, not arbitrary user shell input.

Compensation is best-effort and not a transaction. A command that fails or
times out may have partially changed the remote host. No SSH runs at plan time.
"""
from dataclasses import dataclass,field
from hashlib import sha256
from hmac import compare_digest
import json
import math
import re
import subprocess
import time

from .envoy import Deployment
from .orm_tools import sync_call

_NAME=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


@dataclass(frozen=True)
class Stage:
    task: str
    rollback: str | None = None


@dataclass(frozen=True)
class PlannedCommand:
    host: str
    task: str
    argv: tuple = field(repr=False)
    rollback_task: str | None = None
    rollback_argv: tuple | None = field(default=None,repr=False)


@dataclass(frozen=True)
class DeploymentReport:
    completed: tuple
    failure: tuple | None
    compensated: tuple
    compensation_failures: tuple
    uncompensated: tuple

    @property
    def success(self):
        return self.failure is None


class GroupDeployment:
    def __init__(self,deployment,groups):
        if not isinstance(deployment,Deployment) or not isinstance(groups,dict) or not 1<=len(groups)<=32:
            raise ValueError("Expected deployment and host groups")
        self.deployment=deployment
        from types import MappingProxyType
        checked={}
        for name,hosts in groups.items():
            if not isinstance(name,str) or not _NAME.fullmatch(name):
                raise ValueError("Invalid host group")
            checked[name]=tuple(deployment.select_hosts(hosts))
        self.groups=MappingProxyType(checked)

    def plan(self,group,stages,*,actor,authorize,enabled=None):
        if not isinstance(group,str) or group not in self.groups or not isinstance(stages,(list,tuple)) or not 1<=len(stages)<=100:
            raise ValueError("Invalid deployment selection")
        if actor is None or not callable(authorize) or enabled is not None and not callable(enabled):
            raise PermissionError("Explicit deployment policy required")
        for stage in stages:
            if (not isinstance(stage,Stage) or not isinstance(stage.task,str)
                    or stage.task not in self.deployment.tasks
                    or stage.rollback is not None and (not isinstance(stage.rollback,str)
                        or stage.rollback not in self.deployment.tasks)):
                raise ValueError("Unknown deployment stage")
        rows=[]
        for stage in stages:  # Finish one stage across hosts before proceeding.
            for host in self.groups[group]:
                if enabled is not None:
                    decision=sync_call(enabled,host,stage.task)
                    if type(decision) is not bool:
                        raise ValueError("Expected strict deployment condition")
                    if not decision:
                        continue
                for operation in (stage.task,stage.rollback):
                    if operation is not None and sync_call(authorize,actor,host,operation) is not True:
                        raise PermissionError("Deployment denied")
                rows.append(PlannedCommand(host,stage.task,tuple(self.deployment.command(host,stage.task)),
                    stage.rollback,None if stage.rollback is None else tuple(self.deployment.command(host,stage.rollback))))
                if len(rows)>1000:
                    raise ValueError("Deployment command budget exceeded")
        return tuple(rows)

    @staticmethod
    def digest(plan):
        return sha256(json.dumps([[r.host,r.task,r.argv,r.rollback_task,r.rollback_argv] for r in plan],
                                 ensure_ascii=True,separators=(",",":")).encode()).hexdigest()

    def execute(self,group,stages,*,actor,authorize,expected,enabled=None,
                timeout=300,rollback_timeout=120,command_timeout=60,runner=subprocess.run):
        if (any(type(v) not in (int,float) or not math.isfinite(v) or not .1<=v<=3600
                for v in (timeout,rollback_timeout,command_timeout)) or not callable(runner)):
            raise ValueError("Invalid deployment deadline")
        plan=self.plan(group,stages,actor=actor,authorize=authorize,enabled=enabled)
        if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected) or not compare_digest(self.digest(plan),expected):
            raise ValueError("Deployment plan changed")
        completed=[]
        failure=None
        compensated=[]
        errors=[]
        uncompensated=[]

        def run(argv,deadline):
            remaining=deadline-time.monotonic()
            if remaining<=0:
                return "deadline"
            try:
                result=sync_call(runner,list(argv),shell=False,check=True,timeout=min(command_timeout,remaining),
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                return None if result.returncode==0 else "nonzero"
            except subprocess.TimeoutExpired:
                return "timeout"
            except subprocess.CalledProcessError:
                return "nonzero"
            except OSError:
                return "launch-failed"

        deadline=time.monotonic()+timeout
        for row in plan:
            if sync_call(authorize,actor,row.host,row.task) is not True:
                reason='denied'
            elif row.rollback_task is not None and sync_call(authorize,actor,row.host,row.rollback_task) is not True:
                reason='rollback-denied'
            elif tuple(self.deployment.command(row.host,row.task))!=row.argv or (row.rollback_task is not None and tuple(self.deployment.command(row.host,row.rollback_task))!=row.rollback_argv):
                reason='configuration-changed'
            else:
                reason=run(row.argv,deadline)
            if reason is not None:
                failure=(row.host,row.task,reason)
                break
            completed.append(row)
        if failure is not None:
            deadline=time.monotonic()+rollback_timeout
            for row in reversed(completed):
                if row.rollback_argv is None:
                    uncompensated.append((row.host,row.task))
                    continue
                # Recheck access before every compensating action.
                if sync_call(authorize,actor,row.host,row.rollback_task) is not True:
                    reason="denied"
                elif tuple(self.deployment.command(row.host,row.rollback_task))!=row.rollback_argv:
                    reason='configuration-changed'
                else:
                    reason=run(row.rollback_argv,deadline)
                if reason is None:
                    compensated.append((row.host,row.rollback_task))
                else:
                    errors.append((row.host,row.rollback_task,reason))
        return DeploymentReport(tuple((r.host,r.task) for r in completed),failure,
                                tuple(compensated),tuple(errors),tuple(uncompensated))
