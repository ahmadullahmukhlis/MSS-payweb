from pyweb.request_input import RequestInput

def test_keys():
    assert RequestInput({'x':1}).keys() == ('x',)

def test_missing_keys():
    assert RequestInput({'x':1}).missing_keys('x','y') == ('y',)

def test_filled_all():
    assert RequestInput({'x':0,'y':' '}).filled_all('x','y') is False

def test_filled_any():
    assert RequestInput({'x':0,'y':' '}).filled_any('x','y') is True

def test_is_empty():
    assert RequestInput({}).is_empty() is True

def test_count():
    assert RequestInput({'x':1}).count() == 1

def test_has_path():
    assert RequestInput({'x':{'y':None}}).has_path('x.y') is True

def test_required_path():
    assert RequestInput({'x':[1]}).required_path('x.0') == 1

def test_with_defaults():
    assert RequestInput({'x':None}).with_defaults({'x':1,'y':2}).all() == {'x':None,'y':2}

def test_project_paths():
    assert RequestInput({'x':{'y':None}}).project_paths('x.y','z') == {'x.y':None}
