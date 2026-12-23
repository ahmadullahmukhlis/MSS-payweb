import pytest
from pyweb.dusk_sessions import *

def test_browser_engines():
    assert browser_engines(['chromium','webkit'])==('chromium','webkit')

def test_scenario_names():
    assert scenario_names({'home':lambda b:None})==('home',)

def test_run_scenario():
    assert run_scenario('browser',lambda b:b.upper())=='BROWSER'

def test_run_scenarios():
    assert run_scenarios(2,{'double':lambda b:b*2})=={'double':4}

def test_run_user_scenarios():
    assert run_user_scenarios([1,2],lambda b:b+1)==(2,3)

def test_matrix_plan():
    assert matrix_plan(['chromium','webkit'],{'home':lambda b:None})==(('chromium','home'),('webkit','home'))

def test_run_matrix():
    with pytest.raises(ValueError):run_matrix('https://example.com',[],{'home':lambda b:None})

def test_matrix_summary():
    assert matrix_summary({('chromium','home'):True,('webkit','home'):False})=={'total':2,'passed':1,'failed':1}

def test_matrix_require_pass():
    with pytest.raises(AssertionError):matrix_require_pass({'test':False})

def test_matrix_select():
    assert matrix_select({('chromium','home'):True},'chromium')=={'home':True}
