import pytest
from pyweb.ai_chat_turn_history_window import history_window
def msg(role,content='x'): return dict(role=role,content=content)
ROWS=[msg('system'),msg('user','a'),msg('assistant','b'),msg('user','c')]

def test_all_fit():
    assert history_window(ROWS)==ROWS

def test_recent_user():
    assert history_window(ROWS,max_messages=2)==[ROWS[0],ROWS[-1]]

def test_whole_turn():
    assert history_window(ROWS,max_messages=3)==[ROWS[0],ROWS[-1]]

def test_byte_limit():
    assert history_window(ROWS,max_bytes=2)==[ROWS[0],ROWS[-1]]

def test_latest_pair():
    r=ROWS+[msg('assistant','d')]
    assert history_window(r,max_messages=3)==[r[0],r[-2],r[-1]]

def test_no_system():
    assert history_window([msg('user')])==[msg('user')]

def test_latest_too_large():
    with pytest.raises(ValueError): history_window(ROWS,max_messages=1)

def test_invalid_order():
    with pytest.raises(ValueError): history_window([msg('assistant')])

def test_incomplete_prior():
    with pytest.raises(ValueError): history_window([msg('user'),msg('user')])

def test_multiple_system():
    with pytest.raises(ValueError): history_window([msg('system'),msg('system'),msg('user')])
