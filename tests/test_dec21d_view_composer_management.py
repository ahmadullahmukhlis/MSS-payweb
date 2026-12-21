from pyweb.view_composers import ViewComposers

def test_has_shared():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.has_shared('app')

def test_shared_keys():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.shared_keys()==('app',)

def test_shared_value():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.shared_value('app')=='demo'

def test_forget_shared_many():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.forget_shared_many(['app','missing'])==1

def test_composer_count():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.composer_count('index.html')==1

def test_has_composer():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.has_composer('index.html',f)

def test_remove_composer():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.remove_composer('index.html',f) and not v.has_composer('index.html')

def test_composer_many():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.composer_many(['a.html','b.html'],f).composer_count('b.html')==1

def test_composer_catalog():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.composer_catalog()=={'index.html':1}

def test_clear_composers():
    class Views:
        def render(self,name,**values): return name,values
    v=ViewComposers(Views())
    f=lambda name,data:{'title':'Example'}
    v.share('app','demo').composer('index.html',f)
    assert v.clear_composers()==1 and v.has_shared('app')
