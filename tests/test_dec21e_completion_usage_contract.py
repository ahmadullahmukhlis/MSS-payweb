from pyweb.ai_usage import CompletionResult

def test_validate():
    r=CompletionResult('hello','model',8,2,10)
    assert r.validate() is r

def test_as_dict():
    r=CompletionResult('hello','model',8,2,10)
    assert r.as_dict()['total_tokens']==10

def test_usage():
    r=CompletionResult('hello','model',8,2,10)
    assert r.usage()=={'input_tokens':8,'output_tokens':2,'total_tokens':10}

def test_output_ratio():
    r=CompletionResult('hello','model',8,2,10)
    assert r.output_ratio()==.2

def test_within_budget():
    r=CompletionResult('hello','model',8,2,10)
    assert r.within_budget(input_limit=8,output_limit=2,total_limit=10)

def test_require_budget():
    r=CompletionResult('hello','model',8,2,10)
    assert r.require_budget(input_limit=8,output_limit=2,total_limit=10) is r

def test_text_bytes():
    r=CompletionResult('hello','model',8,2,10)
    assert r.text_bytes()==5

def test_estimated_cost():
    r=CompletionResult('hello','model',8,2,10)
    assert str(r.estimated_cost('1','2'))=='0.000012'

def test_from_dict():
    r=CompletionResult('hello','model',8,2,10)
    assert CompletionResult.from_dict(r.as_dict())==r

def test_redacted():
    r=CompletionResult('hello','model',8,2,10)
    assert 'text' not in r.redacted()
