from pyweb.scout import MeiliEngine

def test_get_documents():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.get_documents(['1','2'])['2']=={'id':'2','name':'A'}

def test_search_ids():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.search_ids('A')==('1',)

def test_search_first():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.search_first('A')['id']=='1'

def test_search_count_estimate():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.search_count_estimate('A')==1

def test_search_exists():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.search_exists('A')

def test_search_batches():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert len(m.search_batches(['A','B']))==2

def test_index_document():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.index_document({'id':'1','name':'A'})==7

def test_index_chunks():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.index_chunks([{'id':'1'},{'id':'2'}],size=1)==(7,7)

def test_delete_chunks():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert m.delete_chunks(['1','2'],size=1)==(7,7)

def test_wait_success():
    from unittest.mock import Mock
    m=object.__new__(MeiliEngine);m.index='items';m.fields=frozenset({'id','name'})
    m._call=Mock(side_effect=lambda method,path,**kwargs: {'id':path.rsplit('/',1)[-1],'name':'A','secret':'x'} if '/documents/' in path and method=='GET' else {'hits':[{'id':'1','name':'A','secret':'x'}],'estimatedTotalHits':1} if path.endswith('/search') else {'taskUid':7})
    assert (setattr(m,'wait_task',lambda *a,**k:'succeeded') or m.wait_success(7))
