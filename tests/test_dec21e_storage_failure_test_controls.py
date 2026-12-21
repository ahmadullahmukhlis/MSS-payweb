from pyweb.testing_storage_scripted_failures import ScriptedStorage

def test_calls():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.calls('get')==0

def test_total_calls():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.total_calls()==0

def test_remaining_failures():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.remaining_failures('get')==(2,)

def test_next_call_fails():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert not s.next_call_fails('get')

def test_fail_next():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.fail_next('get')==1 and s.next_call_fails('get')

def test_clear_failures():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.clear_failures('get') is None and s.remaining_failures('get')==()

def test_reset():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.reset() is None and s.total_calls()==0

def test_assert_calls():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.assert_calls('get',0) is None

def test_assert_no_calls():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.assert_no_calls() is None

def test_report():
    from unittest.mock import Mock
    s=ScriptedStorage(Mock(),{'get':[2]})
    assert s.report()['get']=={'calls':0,'remaining_failures':(2,)}
