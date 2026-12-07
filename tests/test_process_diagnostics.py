import pytest
from pyweb.process_diagnostics import *

def test_python_version():
    assert bool(python_version())

def test_implementation():
    assert bool(implementation())

def test_platform_name():
    assert bool(platform_name())

def test_machine_name():
    assert isinstance(machine_name(),str)

def test_process_id():
    assert process_id()>0

def test_parent_process_id():
    assert parent_process_id()>=0

def test_cpu_count():
    assert cpu_count() is None or cpu_count()>0

def test_monotonic_ms():
    assert monotonic_ms()>=0

def test_disk_total():
    assert disk_total('.')>0

def test_disk_free():
    assert disk_free('.')>=0

def test_disk_used_percent():
    assert 0<=disk_used_percent('.')<=100

def test_runtime_report():
    assert 'python' in runtime_report('.')
