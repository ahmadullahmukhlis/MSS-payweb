import json
from fractions import Fraction
from pyweb.scheduler_task_registration_contract import TaskRegistry

class Scheduler:
    def every(self,seconds,callback): pass

from pyweb.scheduler_task_registration_contract import registry_capacity, registry_contains, registry_diff, registry_due_rate, registry_interval_bounds, registry_prefix, registry_validate_plan, registry_register_plan, registry_require_capacity, registry_json_report

def test_registry_capacity():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_capacity(registry)==2


def test_registry_contains():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_contains(registry,['a','b'])=={'a':True,'b':False}


def test_registry_diff():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_diff(TaskRegistry(Scheduler()),registry)['added']==('a',)


def test_registry_due_rate():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_due_rate(registry)==Fraction(1,60)


def test_registry_interval_bounds():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_interval_bounds(registry)==(60,60)


def test_registry_prefix():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_prefix(registry,'a')==('a',)


def test_registry_validate_plan():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert len(registry_validate_plan(registry,[('b',30,lambda:None)]))==1


def test_registry_register_plan():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_register_plan(registry,[('b',30,lambda:None)])==('b',)


def test_registry_require_capacity():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert registry_require_capacity(registry,2) is registry


def test_registry_json_report():
    registry=TaskRegistry(Scheduler(),max_tasks=3)
    registry.every('a',60,lambda:None)
    assert json.loads(registry_json_report(registry))['remaining_capacity']==2
