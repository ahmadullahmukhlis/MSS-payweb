from contextlib import nullcontext
class Fake:
    def bound(self,k): return k=='db'
    def scope(self): return nullcontext()
    def resolve(self,k): return nullcontext(7)
def _scope(manager):
    with manager as v: return v
from pyweb.container_managed_resources import resource_inventory, require_resources, resource_aliases, resource_call, resource_single, resource_group_keys, resource_groups, resource_report, resource_transform, resource_pipeline

def test_resource_inventory():
    c=Fake()
    assert resource_inventory(['db'])==('db',)


def test_require_resources():
    c=Fake()
    assert require_resources(c,['db'])==('db',)


def test_resource_aliases():
    c=Fake()
    assert _scope(resource_aliases(c,{'database':'db'}))=={'database':7}


def test_resource_call():
    c=Fake()
    assert resource_call(c,['db'],lambda v:v['db'])==7


def test_resource_single():
    c=Fake()
    assert _scope(resource_single(c,'db'))==7


def test_resource_group_keys():
    c=Fake()
    assert resource_group_keys({'a':['db'],'b':['db']})==('db',)


def test_resource_groups():
    c=Fake()
    assert _scope(resource_groups(c,{'a':['db']}))=={'a':{'db':7}}


def test_resource_report():
    c=Fake()
    assert resource_report(c,['db','x'])['missing']==('x',)


def test_resource_transform():
    c=Fake()
    assert _scope(resource_transform(c,['db'],{'db':lambda v:v+1}))=={'db':8}


def test_resource_pipeline():
    c=Fake()
    assert resource_pipeline(c,['db'],[lambda v:v['db']])==(7,)
