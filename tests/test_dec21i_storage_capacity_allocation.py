
from pyweb.storage_disk_capacity_probe import capacity_basis_points, capacity_free_ratio, capacity_project, capacity_release, capacity_candidates, select_capacity_disk, capacity_allocation, capacity_fleet_totals, capacity_threshold_report, capacity_write_plan

def test_capacity_basis_points():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_basis_points(row)==4000


def test_capacity_free_ratio():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_free_ratio(row)==.5


def test_capacity_project():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_project(row,10)['free']==40


def test_capacity_release():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_release(row,10)['free']==60


def test_capacity_candidates():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_candidates({'a':row},10)==('a',)


def test_select_capacity_disk():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert select_capacity_disk({'a':row},10)=='a'


def test_capacity_allocation():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_allocation({'a':row},[10,20])['remaining']['a']['free']==20


def test_capacity_fleet_totals():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_fleet_totals({'a':row})['total']==100


def test_capacity_threshold_report():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_threshold_report(row,minimum_free=60)['free_ok'] is False


def test_capacity_write_plan():
    row={'total':100,'used':40,'free':50,'ready':True}
    assert capacity_write_plan({'a':row},{'file':10})=={'file':'a'}
