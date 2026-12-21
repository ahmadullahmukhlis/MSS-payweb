from pyweb.http_representation_selection import Representation
from types import SimpleNamespace
from starlette.datastructures import Headers

from pyweb.http_representation_selection import representation_inventory, representation_catalog, representation_documents, representation_from_documents, representation_filter, representation_require, representation_from_request, representation_response, representation_renderers, render_negotiated

def test_representation_inventory():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_inventory(rows)==tuple(rows)


def test_representation_catalog():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_catalog(rows)['en']==rows[0]


def test_representation_documents():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_documents(rows)[0]['language']=='en'


def test_representation_from_documents():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_from_documents(representation_documents(rows))==tuple(rows)


def test_representation_filter():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_filter(rows,language='fr')==(rows[1],)


def test_representation_require():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_require(rows,language='fr')==rows[1]


def test_representation_from_request():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_from_request(SimpleNamespace(headers=Headers({'accept-language':'fr'})),rows)==rows[1]


def test_representation_response():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_response(rows[0],b'ok').headers['content-language']=='en'


def test_representation_renderers():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert representation_renderers(rows,{'en':str,'fr':str})['en'][0]==rows[0]


def test_render_negotiated():
    rows=[Representation('en','text/plain','en'),Representation('fr','text/plain','fr')]
    assert render_negotiated(SimpleNamespace(headers=Headers({'accept-language':'fr'})),rows,{'en':lambda v:b'en','fr':lambda v:b'fr'},1).body==b'fr'
