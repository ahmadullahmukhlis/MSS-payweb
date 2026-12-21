import pytest
from pyweb.request_input import RequestInput
from datetime import time
from ipaddress import ip_address, ip_network
from pathlib import PurePosixPath

def test_strict_integer():
    assert RequestInput({'x': 3}).strict_integer('x') == 3
    with pytest.raises(ValueError): RequestInput({'x': True}).strict_integer('x')

def test_strict_boolean():
    assert RequestInput({'x': False}).strict_boolean('x') is False
    with pytest.raises(ValueError): RequestInput({'x': 0}).strict_boolean('x')

def test_ip_address():
    assert RequestInput({'x':'192.0.2.1'}).ip_address('x') == ip_address('192.0.2.1')
    with pytest.raises(ValueError): RequestInput({'x':'fe80::1%eth0'}).ip_address('x')

def test_ip_network():
    assert RequestInput({'x':'192.0.2.0/24'}).ip_network('x') == ip_network('192.0.2.0/24')
    with pytest.raises(ValueError): RequestInput({'x':'192.0.2.1/24'}).ip_network('x')

def test_clock_time():
    assert RequestInput({'x':'12:30:00'}).clock_time('x') == time(12,30)
    with pytest.raises(ValueError): RequestInput({'x':'12:30'}).clock_time('x')

def test_nonempty_string():
    assert RequestInput({'x':' hello '}).nonempty_string('x') == 'hello'
    with pytest.raises(ValueError): RequestInput({'x':' '}).nonempty_string('x')

def test_integer_array():
    assert RequestInput({'x':[1,2]}).integer_array('x') == [1,2]
    with pytest.raises(ValueError): RequestInput({'x':[True]}).integer_array('x')

def test_boolean_array():
    assert RequestInput({'x':[True,False]}).boolean_array('x') == [True,False]
    with pytest.raises(ValueError): RequestInput({'x':[0]}).boolean_array('x')

def test_nested_array():
    assert RequestInput({'x':[{'id':1}]}).nested_array('x')[0].strict_integer('id') == 1
    with pytest.raises(ValueError): RequestInput({'x':[1]}).nested_array('x')

def test_relative_path():
    assert RequestInput({'x':'docs/a.txt'}).relative_path('x') == PurePosixPath('docs/a.txt')
    with pytest.raises(ValueError): RequestInput({'x':'../secret'}).relative_path('x')

    with pytest.raises(ValueError): RequestInput({'x':'a'+chr(92)+'b'}).relative_path('x')
