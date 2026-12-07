import pytest
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.page_routes import discover_pages,page_router


def write(root,name,content):
    path=root/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(content,encoding='utf-8')


def test_index_static_dynamic_and_escaping(tmp_path):
    write(tmp_path,'index.html','<h1>Home</h1>')
    write(tmp_path,'products/index.html','Products')
    write(tmp_path,'products/[slug].html','{{ params.slug }} {{ title }}')
    write(tmp_path,'products/new.html','New product')
    write(tmp_path,'_partials/base.html','Private partial')
    app=Application()
    app.include_router(page_router(tmp_path,authorize=lambda r,p,params:True,context=lambda r,p,params:{'title':'<script>bad</script>'}),prefix='/site')
    with TestClient(app) as client:
        assert client.get('/site/').text=='<h1>Home</h1>'
        assert client.get('/site/products').text=='Products'
        assert client.get('/site/products/new').text=='New product'
        response=client.get('/site/products/hello')
        assert response.text=='hello &lt;script&gt;bad&lt;/script&gt;'
        assert response.headers['cache-control']=='no-store'
        assert client.get('/site/_partials/base').status_code==404
        assert client.post('/site/products/new').status_code==405


def test_explicit_access_policy(tmp_path):
    write(tmp_path,'accounts/[account]/index.html','{{ params.account }}')
    app=Application()
    app.include_router(page_router(tmp_path,authorize=lambda request,page,params:request.headers.get('X-Test-Account')==params['account']))
    with TestClient(app) as client:
        assert client.get('/accounts/7').status_code==404
        assert client.get('/accounts/7',headers={'X-Test-Account':'8'}).status_code==404
        assert client.get('/accounts/7',headers={'X-Test-Account':'7'}).text=='7'
    with pytest.raises(TypeError):page_router(tmp_path,authorize=None)


@pytest.mark.parametrize('paths',[
    ('products.html','products/index.html'),
    ('products/[id].html','products/[slug].html'),
    ('[id]/[id].html',),
    ('bad name.html',),
])
def test_invalid_and_conflicting_pages(tmp_path,paths):
    for name in paths:write(tmp_path,name,'content')
    with pytest.raises(ValueError):discover_pages(tmp_path)


def test_symlink_rejected(tmp_path):
    root=tmp_path/'pages'
    root.mkdir()
    outside=tmp_path/'outside.html'
    outside.write_text('outside')
    (root/'linked.html').symlink_to(outside)
    with pytest.raises(ValueError):discover_pages(root)
