import pytest
from pyweb import telescope_trace as m
class Reader:
    def get(self,principal,correlation,*,limit=100,after=0):
        rows=[{'id':1,'kind':'query','outcome':'ok','duration_ms':3,'count':1},{'id':2,'kind':'log','outcome':'error','duration_ms':0,'count':1}]
        rows=[r for r in rows if r['id']>after]
        return {'correlation':correlation,'events':rows[:limit],'next_after':rows[limit-1]['id'] if len(rows)>limit else None}
ID='a'*32

def test_trace_page_options():
    with pytest.raises(ValueError): m.trace_page_options(501,1)

def test_trace_pages():
    assert len(list(m.trace_pages(Reader(),'u',ID,size=1)))==2

def test_trace_collect():
    assert m.trace_collect(Reader(),'u',ID,size=1,max_pages=1)['complete'] is False

def test_trace_filter():
    assert len(m.trace_filter(Reader().get('u',ID)['events'],outcome='error'))==1

def test_trace_filtered():
    assert len(m.trace_filtered(Reader(),'u',ID,kind='query')['events'])==1

def test_trace_kind_counts():
    assert m.trace_kind_counts(Reader().get('u',ID)['events'])=={'query':1,'log':1}

def test_trace_duration_by_kind():
    assert m.trace_duration_by_kind(Reader().get('u',ID)['events'])['query']==3

def test_trace_errors():
    assert m.trace_errors(Reader().get('u',ID)['events'])[0]['id']==2

def test_trace_require_complete():
    with pytest.raises(RuntimeError): m.trace_require_complete(m.trace_collect(Reader(),'u',ID,size=1,max_pages=1))

def test_trace_export_ndjson():
    import json
    assert len([json.loads(row) for row in m.trace_export_ndjson(Reader(),'u',ID,size=1)])==2
