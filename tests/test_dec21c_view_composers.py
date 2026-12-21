from pyweb.view_composers import ViewComposers
class Views:
    def render(self,name,**values): return name,values
def registry(): return ViewComposers(Views()).share('title','Default')
def test_share(): assert registry().shared()=={'title':'Default'}
def test_share_many(): assert registry().share_many({'x':1}).shared()['x']==1
def test_shared():
    r=registry().share('items',[1])
    r.shared()['items'].append(2)
    assert r.shared()['items']==[1]
def test_forget_shared():
    r=registry();assert r.forget_shared('title') and r.shared()=={}
def test_composer():
    assert registry().composer('page.html',lambda name,data:{'x':1}).context('page.html')['x']==1
def test_forget_composers():
    r=registry().composer('page.html',lambda n,d:{})
    assert r.forget_composers('page.html')==1
def test_composer_names(): assert registry().composer('*',lambda n,d:{}).composer_names()==('*',)
def test_context():
    r=registry().composer('*',lambda n,d:{'title':'Composed'})
    assert r.context('page.html',{'title':'Explicit'})['title']=='Explicit'
def test_render(): assert registry().render('page.html',x=1)==('page.html',{'title':'Default','x':1})
def test_clear():
    r=registry();r.clear();assert r.shared()=={} and r.composer_names()==()
