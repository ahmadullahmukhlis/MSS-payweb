from unittest.mock import Mock
from pyweb.folio_navigation import Navigation

def test_menu():
    n=object.__new__(Navigation);n.context=Mock(return_value={"navigation":()})
    assert n.menu(None,active="a",active_parameters={"id":"1"})==()
    n.context.assert_called_once_with(None,active="a",active_parameters={"id":"1"})

def test_missing_breadcrumb():
    n=object.__new__(Navigation);n.items={}
    assert n.breadcrumbs(None,"unknown",active_parameters={})==()
