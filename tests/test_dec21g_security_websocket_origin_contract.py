from fastapi import FastAPI
from pyweb.security_websocket_origin_guard import WebSocketOriginGuard

from pyweb.security_websocket_origin_guard import canonical_origin, origin_inventory, origin_allowed, origin_header_values, websocket_origin_decision, require_websocket_origin, restricted_origins, origin_changes, guarded_websocket, install_websocket_origin_guard

def test_canonical_origin():
    assert canonical_origin('https://EXAMPLE.com:443')=='https://example.com'


def test_origin_inventory():
    assert origin_inventory(['https://example.com','https://example.com:443'])==('https://example.com',)


def test_origin_allowed():
    assert origin_allowed('https://example.com',['https://example.com'])


def test_origin_header_values():
    assert origin_header_values([(b'Origin',b'https://example.com')])==('https://example.com',)


def test_websocket_origin_decision():
    assert websocket_origin_decision([],['https://example.com'])=={'allowed':False,'reason':'missing'}


def test_require_websocket_origin():
    assert require_websocket_origin([(b'origin',b'https://example.com')],['https://example.com'])=='https://example.com'


def test_restricted_origins():
    assert restricted_origins(['https://a.com','https://b.com'],['https://a.com'])==('https://a.com',)


def test_origin_changes():
    assert origin_changes(['https://a.com'],['https://b.com'])['added']==('https://b.com',)


def test_guarded_websocket():
    assert guarded_websocket(lambda *a:None,['https://a.com']).origins==frozenset({'https://a.com'})


def test_install_websocket_origin_guard():
    assert install_websocket_origin_guard(FastAPI(),['https://a.com']).user_middleware[0].cls is WebSocketOriginGuard
