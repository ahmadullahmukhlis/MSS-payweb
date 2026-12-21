from pyweb.ai_usage import CompletionResult

from pyweb.ai_usage_model_aggregation import usage_totals, usage_model_names, usage_by_model, usage_top_models, usage_output_ratio, usage_budget_remaining, usage_budget_status, usage_model_budget_status, usage_average_per_call, usage_json_report

def test_usage_totals():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_totals(rows)=={'input_tokens':4,'output_tokens':6,'total_tokens':10,'calls':2}


def test_usage_model_names():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_model_names(rows)==('a','b')


def test_usage_by_model():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_by_model(rows,'a')['total_tokens']==5


def test_usage_top_models():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_top_models(rows,limit=1)==('a',)


def test_usage_output_ratio():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_output_ratio(rows)==0.6


def test_usage_budget_remaining():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_budget_remaining(rows,budget=12)==2


def test_usage_budget_status():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_budget_status(rows,budget=8)['overage']==2


def test_usage_model_budget_status():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_model_budget_status(rows,{'a':4})['a']['within_budget'] is False


def test_usage_average_per_call():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert usage_average_per_call(rows)==5


def test_usage_json_report():
    rows=[CompletionResult('private','a',2,3,5),CompletionResult('private','b',2,3,5)]
    assert 'private' not in usage_json_report(rows)
