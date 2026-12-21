from pyweb.console import CommandResult as R
import pytest

r=R(0,'start\nend\n','warning\n')

def test_assert_stdout():
    assert r.assert_stdout('start\nend\n') is r

def test_assert_stderr():
    assert r.assert_stderr('warning\n') is r

def test_assert_silent():
    assert R(0,'','').assert_silent().code == 0

def test_assert_output_contains_all():
    assert r.assert_output_contains_all('end','start') is r

def test_assert_output_contains_any():
    assert r.assert_output_contains_any('absent','end') is r

def test_assert_output_contains_none():
    assert r.assert_output_contains_none('error','failed') is r

def test_assert_has_line():
    assert r.assert_has_line('end') is r

def test_assert_missing_line():
    assert r.assert_missing_line('en') is r

def test_assert_output_byte_limit():
    assert r.assert_output_byte_limit(10) is r

def test_assert_exit_code_not_in():
    assert r.assert_exit_code_not_in([1,2]) is r

def test_failure_cases():
    with pytest.raises(AssertionError): r.assert_silent()
    with pytest.raises(AssertionError): r.assert_output_contains_any('missing')
    with pytest.raises(AssertionError): r.assert_output_byte_limit(1)
