from pyweb.events_listener_payload_isolation import *
import asyncio
class Bus:
    def listen(self,name,callback): self.callback=callback

def test_payload_field_contract():
    assert payload_field_contract({"a":1},required=["a"],allowed=["a"])=={"a":1}

def test_payload_defaults():
    assert payload_defaults({},{"a":1},allowed=["a"])=={"a":1}

def test_payload_redact():
    assert payload_redact({"token":"abc"},["token"])=={"token":"[REDACTED]"}

def test_payload_validate_types():
    assert payload_validate_types({"a":1},{"a":int})=={"a":1}

def test_payload_transform():
    assert payload_transform({"a":"x"},{"a":str.upper})=={"a":"X"}

def test_payload_authorized_projection():
    assert payload_authorized_projection({"a":1},["a"],actor="u",authorize=lambda *a:True)=={"a":1}

def test_contract_listener():
    assert contract_listener(lambda p:p["a"],allowed=["a"])({"a":1})==1

def test_listen_contract():
    assert listen_contract(Bus(),"x",lambda p:p["a"],allowed=["a"])({"a":1})==1

def test_conditional_isolated_callback():
    assert conditional_isolated_callback(lambda p:p,lambda p:False)({"a":1}) is None

def test_async_contract_listener():
    assert asyncio.run(async_contract_listener(lambda p:p["a"],allowed=["a"])({"a":1}))==1
