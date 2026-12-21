from pyweb.ai_provider_chat_message_validation import ChatContract
import pytest
class P:
    def complete(self,messages): return messages
c=ChatContract(P(),max_messages=5,max_bytes=20)
rows=[{'role':'system','content':'S'},{'role':'user','content':'Hello'}]

def test_message_count():
    assert c.message_count(rows)==2

def test_content_sizes():
    assert c.content_sizes(rows)==(1,5)

def test_remaining_capacity():
    assert c.remaining_capacity(rows)==(3,14)

def test_require_system_first():
    assert c.require_system_first(rows)==rows

def test_require_pending_user():
    assert c.require_pending_user(rows)==rows

def test_require_turn_order():
    assert c.require_turn_order(rows)==rows

def test_message_role_indices():
    assert c.message_role_indices(rows,'user')==(1,)

def test_message_role_bytes():
    assert c.message_role_bytes(rows)=={'system':1,'user':5}

def test_require_nonblank_messages():
    assert c.require_nonblank_messages(rows)==rows

def test_complete_strict_turns():
    assert c.complete_strict_turns(rows)==rows
