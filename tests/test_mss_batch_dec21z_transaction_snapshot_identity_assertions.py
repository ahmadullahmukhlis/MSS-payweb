from pyweb import testing_transaction_boundaries as m
import pytest
a=[(1,'old'),(2,'keep')]
b=[(1,'new'),(2,'keep'),(3,'new')]

def test_snapshot_identity_index():
    assert m.snapshot_identity_index(a)[(1,)]==(1,'old')

def test_snapshot_identity_diff():
    assert m.snapshot_identity_diff(a,b)['changed']==((1,),)

def test_snapshot_require_identity_set():
    assert m.snapshot_require_identity_set(a,b[:2])['changed']==((1,),)

def test_snapshot_assert_no_removals():
    assert m.snapshot_assert_no_removals(a,b)['added']==((3,),)

def test_snapshot_assert_only_changes():
    assert m.snapshot_assert_only_changes(a,b,[(1,),(3,)])['unchanged']==((2,),)

def test_snapshot_change_counts():
    assert m.snapshot_change_counts(a,b)=={'added':1,'removed':0,'changed':1,'unchanged':1}

def test_snapshot_changed_rows():
    assert m.snapshot_changed_rows(a,b)[(1,)]['after']==(1,'new')

def test_snapshot_require_unchanged_fields():
    assert m.snapshot_require_unchanged_fields(a,b,fields=[0])

def test_snapshot_assert_identity_delta():
    assert m.snapshot_assert_identity_delta(a,b,added=[(3,)],changed=[(1,)])['added']==((3,),)

def test_assert_query_identity_delta():
    assert _query()['added']==((3,),)

def _query():
    from sqlalchemy import create_engine,text
    from sqlalchemy.orm import Session
    engine=create_engine('sqlite://')
    try:
        with Session(engine) as s:
            s.execute(text('create table items(id integer primary key, name text)'))
            s.execute(text("insert into items values(1,'old'),(2,'keep')"))
            def change(session):
                session.execute(text("update items set name='new' where id=1"))
                session.execute(text("insert into items values(3,'new')"))
            return m.assert_query_identity_delta(s,text('select id,name from items order by id'),change,added=[(3,)],changed=[(1,)])
    finally: engine.dispose()
def test_duplicate_key():
    with pytest.raises(ValueError): m.snapshot_identity_index([(1,'a'),(1,'b')])
