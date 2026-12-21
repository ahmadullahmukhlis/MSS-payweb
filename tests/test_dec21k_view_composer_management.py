import pytest
from pyweb.view_composers import ViewComposers

class Renderer:
    def render(self,name,**data): return (name,data)

def views(): return ViewComposers(Renderer())

def test_share_if_missing():
    v=views()
    assert v.share_if_missing('a',1)
    assert not v.share_if_missing('a',2)
    assert v.shared_value('a')==1

def test_replace_shared():
    v=views().share('a',1).replace_shared({'b':2})
    assert v.shared()=={'b':2}

def test_pull_shared():
    v=views().share('a',1)
    assert v.pull_shared('a')==1
    assert not v.has_shared('a')

def test_clear_shared():
    v=views().share('a',1).composer('*',lambda n,d:{})
    assert v.clear_shared()==1
    assert v.composer_count('*')==1

def test_shared_only():
    assert views().share_many({'a':1,'b':2}).shared_only('a','c')=={'a':1}

def test_shared_except():
    assert views().share_many({'a':1,'b':2}).shared_except('a')=={'b':2}

def test_composer_if_missing():
    v=views()
    f=lambda n,d:{}
    assert v.composer_if_missing('*',f)
    assert not v.composer_if_missing('*',f)

def test_effective_composer_count():
    v=views().composer('*',lambda n,d:{}).composer('a.html',lambda n,d:{})
    assert v.effective_composer_count('a.html')==2

def test_render_many():
    v=views().share('a',1)
    assert v.render_many([('a.html',{'b':2}),('b.html',{})]) == (('a.html',{'a':1,'b':2}),('b.html',{'a':1}))

def test_context_only():
    assert views().share_many({'a':1,'b':2}).context_only('a.html',['b'])=={'b':2}
