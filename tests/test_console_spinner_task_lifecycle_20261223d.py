import io,pytest
from pyweb import cli_spinner as m
@pytest.fixture
def stream():return io.StringIO()

def test_spinner_label(stream):
    assert m.spinner_label('Build')=='Build'

def test_spinner_tasks(stream):
    assert m.spinner_tasks({'Build':lambda:1})[0][0]=='Build'

def test_run_spinner(stream):
    assert m.run_spinner('Build',lambda:3,stream=stream)==3 and 'DONE' in stream.getvalue()

def test_run_spinner_async(stream):
    import asyncio
    assert asyncio.run(m.run_spinner_async('Build',lambda:3,stream=stream))==3

def test_spinner_sequence(stream):
    assert m.spinner_sequence({'Build':lambda:1,'Test':lambda:2},stream=stream)=={'Build':1,'Test':2}

def test_spinner_settled(stream):
    def fail():raise ValueError('private')
    assert m.spinner_settled({'Build':fail},stream=stream)['errors']=={'Build':'ValueError'}

def test_spinner_report(stream):
    assert m.spinner_report({'results':{'Build':1},'errors':{}})['success']

def test_spinner_require_success(stream):
    with pytest.raises(RuntimeError):m.spinner_require_success({'results':{},'errors':{'Build':'ValueError'}})

def test_spinner_selected(stream):
    assert m.spinner_selected({'Build':lambda:1,'Test':lambda:2},['Test'],stream=stream)=={'Test':2}

def test_spinner_timed(stream):
    assert m.spinner_timed('Build',lambda:1,stream=stream)['result']==1
