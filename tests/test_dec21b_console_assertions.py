from pyweb.console import CommandResult

def test_assert_output_lines():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_lines(['hello','world']) is result

def test_assert_output_order():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_order('hello','world') is result

def test_assert_output_count():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_count('o',2) is result

def test_assert_output_starts_with():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_starts_with('hello') is result

def test_assert_output_ends_with():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_ends_with('world\n') is result

def test_assert_output_matches():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_matches(r'hello\s+world') is result

def test_assert_output_not_matches():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_output_not_matches(r'error') is result

def test_assert_json_output():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_json_output({'ok': True}, stderr=True) is result

def test_assert_line_count():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_line_count(2) is result

def test_assert_exit_code_in():
    result=CommandResult(0,'hello\nworld\n','{"ok":true}')
    assert result.assert_exit_code_in([0,1]) is result
