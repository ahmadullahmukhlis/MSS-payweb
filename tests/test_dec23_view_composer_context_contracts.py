from pyweb.view_composers import *
class Renderer:
    def render(self,name,**values): return name,values
def registry(): return ViewComposers(Renderer()).share("title","A")

def test_context_require():
    assert registry().context_require("a.html",["title"])=={"title":"A"}

def test_context_without():
    assert registry().context_without("a.html",["title"])=={}

def test_context_schema():
    assert registry().context_schema("a.html",{"title":str})=={"title":"A"}

def test_render_projected():
    assert registry().render_projected("a.html",["title"])==("a.html",{"title":"A"})

def test_render_checked():
    assert registry().render_checked("a.html",{"title":str})==("a.html",{"title":"A"})

def test_fork():
    assert registry().fork().shared()=={"title":"A"}

def test_composer_replace():
    assert registry().composer_replace("a.html",[lambda n,v:{"x":1}]).context("a.html")["x"]==1

def test_composer_remove_many():
    assert registry().composer_remove_many(["a.html"])==0

def test_shared_compare_exchange():
    assert registry().shared_compare_exchange("title","A","B")

def test_context_report():
    assert registry().context_report("a.html")["keys"]==("title",)
