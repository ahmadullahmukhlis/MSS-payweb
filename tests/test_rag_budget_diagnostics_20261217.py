import pytest
from pyweb import ai_rag_context_byte_budget as m
class Index:
    def search(self,vector,limit):return [{"id":"a","text":"hello"},{"id":"b","text":"world"}][:limit]
class Provider:
    def embed(self,question):return [1]
    def complete(self,messages):return "answer"
def rag():return m.BudgetedRAG(Provider(),Index(),max_context_bytes=100)

def test_context_bytes():
    assert rag().context_bytes([])==2

def test_question_bytes():
    assert rag().question_bytes("é")==2

def test_validate_question():
    with pytest.raises(ValueError):
        rag().validate_question(" ")

def test_remaining_context():
    assert rag().remaining_context([])==98

def test_fits_context():
    assert rag().fits_context([])

def test_select_references():
    assert len(rag().select_references([{"id":"a","text":"x"},{"id":"a","text":"y"}]))==1

def test_retrieve_references():
    assert rag().retrieve_references("question",limit=1)[0]["id"]=="a"

def test_budget_report():
    assert rag().budget_report([])["remaining_bytes"]==98

def test_preview():
    assert len(rag().preview("question",limit=1)["sources"])==1

def test_answer_bounded():
    assert rag().answer_bounded("question",limit=1)["answer"]=="answer"
