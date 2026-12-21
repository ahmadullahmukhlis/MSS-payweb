from contextlib import contextmanager
class DB:
    @contextmanager
    def transaction(self): yield object()
from pyweb.orm_pivot_difference import pivot_sync_plan, pivot_add_plan, pivot_remove_plan, pivot_toggle_plan, pivot_plan_counts, pivot_no_changes, pivot_authorized_plan, pivot_apply_plan, pivot_sync_transaction, pivot_attributes_delta

def test_pivot_sync_plan():
    assert pivot_sync_plan([1,2],[2,3])['attach']==(3,)


def test_pivot_add_plan():
    assert pivot_add_plan([1],[2])['detach']==()


def test_pivot_remove_plan():
    assert pivot_remove_plan([1,2],[1])['detach']==(1,)


def test_pivot_toggle_plan():
    assert pivot_toggle_plan([1],[1,2])['attach']==(2,)


def test_pivot_plan_counts():
    assert pivot_plan_counts(pivot_sync_plan([1],[2]))=={'attach':1,'detach':1,'keep':0}


def test_pivot_no_changes():
    assert pivot_no_changes([1],[1])


def test_pivot_authorized_plan():
    assert pivot_authorized_plan([1],[2],actor=1,authorize=lambda *a:True)['attach']==(2,)


def test_pivot_apply_plan():
    assert pivot_apply_plan(pivot_sync_plan([1],[2]),lambda v:None,lambda v:None)['attach']==1


def test_pivot_sync_transaction():
    assert pivot_sync_transaction(DB(),[1],[2],actor=1,authorize=lambda *a:True,attach=lambda *a:None,detach=lambda *a:None)['detach']==1


def test_pivot_attributes_delta():
    assert pivot_attributes_delta({1:{'x':1}},{1:{'x':2}})['update']=={1:{'x':2}}
