import importlib
from pathlib import Path
import pytest

@pytest.fixture
def pipe(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'packages/pipeline/src'))
    return importlib.import_module('mss_pyweb_pipeline').Pipeline

def plus(x,n): return n(x+1)
def double(x,n): return n(x*2)
def test_prepend(pipe):
    assert pipe([plus]).prepend(double).run(2,lambda x:x)==5
def test_replace(pipe):
    assert pipe([plus]).replace(double).steps()==(double,)
def test_without(pipe):
    assert pipe([plus,double]).without(plus).steps()==(double,)
def test_steps(pipe):
    assert pipe([plus]).steps()==(plus,)
def test_count(pipe):
    assert pipe([plus,double]).count()==2
def test_when(pipe):
    assert pipe().when(True,plus).count()==1
def test_unless(pipe):
    assert pipe().unless(True,plus).count()==0
def test_then_return(pipe):
    assert pipe([plus,double]).then_return(2)==6
def test_run_finally(pipe):
    result=[]
    def fail(x): raise ValueError('failed')
    with pytest.raises(ValueError):
        pipe().run_finally(2,fail,lambda:result.append('done'))
    assert result==['done']
def test_transform(pipe):
    assert pipe([plus]).transform(lambda x:x*3).then_return(2)==9
