from pyweb.ai_retrieval_regression_gate import *
CASES=[("test",["a"])]
def search(query,*,limit): return [{"id":"a"}]

def test_retrieval_case_inventory():
    assert retrieval_case_inventory(CASES)==(("test",("a",)),)

def test_retrieval_case_digest():
    assert len(retrieval_case_digest(CASES))==64

def test_retrieval_case_split():
    assert retrieval_case_split([*CASES,("other",["b"])],train_count=1)[0]==(("test",("a",)),)

def test_retrieval_cutoffs():
    assert retrieval_cutoffs([5,1])==(1,5)

def test_compare_retrieval_cutoffs():
    assert compare_retrieval_cutoffs(CASES,search,search,cutoffs=[1])[1]["ready"]

def test_retrieval_require_regression_free():
    assert retrieval_require_regression_free(compare_retrieval(CASES,search,search,k=1))["ready"]

def test_retrieval_require_cutoffs():
    assert len(retrieval_require_cutoffs(compare_retrieval_cutoffs(CASES,search,search,cutoffs=[1])))==1

def test_retrieval_minimum_metrics():
    assert retrieval_minimum_metrics(compare_retrieval(CASES,search,search,k=1),{"recall_at_k":1})==()

def test_retrieval_release_gate():
    assert retrieval_release_gate(CASES,search,search,cutoffs=[1])["ready"]

def test_retrieval_case_summary():
    assert retrieval_case_summary(CASES)=={"cases":1,"labels":1,"unique_labels":1}
