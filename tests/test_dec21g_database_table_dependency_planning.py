import pytest
from sqlalchemy import MetaData,Table,Column,Integer,ForeignKey

@pytest.fixture
def m():
    m=MetaData();Table('parent',m,Column('id',Integer,primary_key=True));Table('child',m,Column('id',Integer,primary_key=True),Column('parent_id',ForeignKey('parent.id')))
    return m

from pyweb.database_schema_table_dependency_order import dependency_levels, parallel_creation_batches, parallel_drop_batches, dependency_depth, dependency_paths, dependency_changes, dependency_is_valid, require_dependency_order, dependency_affected, dependency_release_plan

def test_dependency_levels(m):
    assert dependency_levels(m)=={'parent':0,'child':1}


def test_parallel_creation_batches(m):
    assert parallel_creation_batches(m)==(('parent',),('child',))


def test_parallel_drop_batches(m):
    assert parallel_drop_batches(m)==(('child',),('parent',))


def test_dependency_depth(m):
    assert dependency_depth(m)==2


def test_dependency_paths(m):
    assert dependency_paths(m,'parent','child')==( ('parent','child'),)


def test_dependency_changes(m):
    assert dependency_changes(m,m)=={'added':(),'removed':()}


def test_dependency_is_valid(m):
    assert not dependency_is_valid(m,['child','parent'])


def test_require_dependency_order(m):
    assert require_dependency_order(m,['parent','child'])==('parent','child')


def test_dependency_affected(m):
    assert dependency_affected(m,['parent'])==('parent','child')


def test_dependency_release_plan(m):
    assert dependency_release_plan(m,['parent'])['drop']==('child','parent')
