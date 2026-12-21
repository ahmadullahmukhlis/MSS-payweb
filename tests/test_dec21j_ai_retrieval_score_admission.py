class Index:
    def __init__(self,rows):self.rows=rows
    def search(self,vector,limit):return self.rows[:limit]

from pyweb.ai_retrieval_score_threshold import score_band, score_margin, score_gap_filter, score_threshold_plan, score_threshold_require, score_histogram, score_rank_authorized, score_context_budget, score_selection_delta, score_search_context

def test_score_band():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_band(rows,.7,1)==(rows[0],)


def test_score_margin():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert abs(score_margin(rows)-.5)<1e-9


def test_score_gap_filter():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_gap_filter(rows,gap=.2)==(rows[0],)


def test_score_threshold_plan():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_threshold_plan(rows,.7,minimum=2)['ready'] is False


def test_score_threshold_require():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_threshold_require(rows,.7)==(rows[0],)


def test_score_histogram():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_histogram(rows,[.5])==(1,1)


def test_score_rank_authorized():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_rank_authorized(rows,actor=1,authorize=lambda a,k:k=='b')==(rows[1],)


def test_score_context_budget():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_context_budget(rows,max_bytes=1)==(rows[0],)


def test_score_selection_delta():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_selection_delta([],rows)['added']==('a','b')


def test_score_search_context():
    rows=[{'id':'a','text':'a','score':.8},{'id':'b','text':'b','score':.3}]
    assert score_search_context(Index(rows),[1],actor=1,authorize=lambda *a:True)==(rows[0],)
