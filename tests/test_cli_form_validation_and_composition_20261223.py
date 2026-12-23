import pytest
from pyweb.prompt_forms import *
@pytest.fixture
def qs():return (Question('name','Name'),Question('enabled','Enabled',kind='confirm'))

def test_validate_questions(qs):
    assert validate_questions(qs)==qs

def test_question_names(qs):
    assert question_names(qs)==('name','enabled')

def test_question_catalog(qs):
    assert question_catalog(qs)['enabled']['kind']=='confirm'

def test_select_questions(qs):
    assert select_questions(qs,['enabled'])==(qs[1],)

def test_merge_questions(qs):
    with pytest.raises(ValueError):merge_questions(qs,qs)

def test_answer_type_valid(qs):
    assert answer_type_valid(qs[1],True) and not answer_type_valid(qs[1],1)

def test_validate_answers(qs):
    assert validate_answers(qs,{'name':'A','enabled':True})['enabled'] is True

def test_answer_document(qs):
    assert answer_document(qs,{'name':'A','enabled':False})=={'name':'A','enabled':False}

def test_answer_diff(qs):
    assert answer_diff(qs,{'name':'A','enabled':True},{'name':'B','enabled':True})=={'name':{'before':'A','after':'B'}}

def test_collect_validated(qs):
    with pytest.raises(ValueError):collect_validated(None,[])
