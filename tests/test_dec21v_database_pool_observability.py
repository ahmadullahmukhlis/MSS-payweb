import pytest
from pyweb import database_pool_observability as p
from pyweb.database import Database
A={"type":"QueuePool","size":10,"checkedout":4,"overflow":0}
B={"type":"QueuePool","size":10,"checkedout":8,"overflow":1}
def test_headroom(): assert p.pool_headroom(A)==6
def test_checkout(): assert not p.pool_checkout_budget(A,3)["ready"]
def test_overflow(): assert not p.pool_overflow_budget(B,0)["ready"]
def test_inventory():
    d=Database("sqlite://")
    try: assert "main" in p.pool_inventory({"main":d})
    finally: d.dispose()
def test_capacity(): assert p.pool_total_capacity({"a":A,"b":B})==20
def test_checked(): assert p.pool_total_checked_out({"a":A,"b":B})==12
def test_utilization(): assert p.pool_fleet_utilization({"a":A,"b":B})==.6
def test_changes(): assert p.pool_fleet_changes({"a":A},{"a":B})["changes"]["a"]["checkedout"]==4
def test_threshold(): assert not p.pool_threshold_report({"a":B},{"a":.5})["ready"]
def test_operational():
    d=Database("sqlite://")
    try: assert p.pool_operational_report({"main":d},{})["thresholds"]["ready"]
    finally: d.dispose()
