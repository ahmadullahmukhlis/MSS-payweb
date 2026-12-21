from pyweb.testing_storage_failure_adapter import FailingStorage

def _fails(a):
    try: a.get('k')
    except OSError: return True
    return False

def _scope_test(storage):
    with failure_scope(storage,operations=['get'],fail_count=1) as a:
        assert _fails(a)
    return a.counts()=={'get':0}

from pyweb.testing_storage_failure_adapter import failure_remaining, failure_calls_before_fault, failure_snapshot, failure_policy, failure_subset, assert_failure_calls, assert_fault_exhausted, retry_storage, failure_plan, failure_scope

def test_failure_remaining():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_remaining(a,'get')==2


def test_failure_calls_before_fault():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_calls_before_fault(a,'get')==1


def test_failure_snapshot():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_snapshot(a)['operations']==('get',)


def test_failure_policy():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_policy(a,fail_count=1).fail_count==1


def test_failure_subset():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_subset(a,['get']).fail_after==1


def test_assert_failure_calls():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert assert_failure_calls(a,'get',0)


def test_assert_fault_exhausted():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert (a.get('k')=='k') and all(_fails(a) for _ in range(2)) and assert_fault_exhausted(a,'get')


def test_retry_storage():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert retry_storage(failure_policy(a,fail_count=1),'get','k')=='k'


def test_failure_plan():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert failure_plan(a,'get')['before_failure']==1


def test_failure_scope():
    a=FailingStorage(type('Storage',(),{'get':lambda self,k:k})(),operations=['get'],fail_after=1,fail_count=2)
    assert _scope_test(a.storage)
