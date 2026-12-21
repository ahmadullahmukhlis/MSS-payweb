from pyweb.ai_rag_context_byte_budget import BudgetedRAG
import pytest
r=BudgetedRAG(None,None,max_context_bytes=100,max_question_bytes=20)
rows=[{'id':'a','text':'hello'},{'id':'b','text':'world'}]

def test_require_context():
    assert r.require_context(rows)==rows

def test_reference_ids():
    assert r.reference_ids(rows)==('a','b')

def test_reference_lookup():
    assert r.reference_lookup(rows,'b')['text']=='world'

def test_reference_text_bytes():
    assert r.reference_text_bytes(rows)==10

def test_reference_subset():
    assert r.reference_subset(rows,['b'])==[rows[1]]

def test_context_digest():
    assert len(r.context_digest(rows))==64

def test_context_report():
    assert r.context_report(rows)['count']==2

def test_reference_messages():
    assert r.reference_messages('Question?',rows)[0]['role']=='system'

def test_answer_from_references():
    assert r.answer_from_references('Question?',[])=={'answer':None,'sources':[]}

def test_retrieve_filtered_references():
    assert _filter()==[rows[0]]

def _filter():
    class Provider:
        def embed(self,q): return [1]
    class Index:
        def search(self,v,limit): return rows
    obj=BudgetedRAG(Provider(),Index(),max_context_bytes=100)
    return obj.retrieve_filtered_references('question',lambda v:v['id']=='a')
