from pyweb.ai_retrieval_document_diversity import document_counts, document_coverage, diversity_ratio, document_best_hits, diverse_authorized, diverse_report, require_document_coverage, document_quota_remaining, document_selection_changes, diverse_context

def test_document_counts():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert document_counts(hits)=={'a':2,'b':1}


def test_document_coverage():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert document_coverage(hits)==2


def test_diversity_ratio():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert diversity_ratio(hits)==2/3


def test_document_best_hits():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert document_best_hits(hits)[0]['id']=='1'


def test_diverse_authorized():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert [r['id'] for r in diverse_authorized(hits,actor=1,authorize=lambda u,d,i:d=='b')]==['3']


def test_diverse_report():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert diverse_report(hits,limit=2)['documents']=={'a':1,'b':1}


def test_require_document_coverage():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert len(require_document_coverage(hits,2,limit=2))==2


def test_document_quota_remaining():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert document_quota_remaining(hits,2)=={'a':0,'b':1}


def test_document_selection_changes():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert document_selection_changes(hits,hits[:1])['removed']==('b',)


def test_diverse_context():
    hits=[{'id':'1','document':'a','score':.9,'text':'x'},{'id':'2','document':'a','score':.8,'text':'y'},{'id':'3','document':'b','score':.7,'text':'z'}]
    assert diverse_context(hits,limit=2,max_bytes=2)['bytes']==2
