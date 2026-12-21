from pyweb.notification_coalescing_plan import coalescing_inventory, coalescing_counts, coalescing_savings, coalesced_payloads, coalesced_merge, coalesced_chunk_plan, coalesced_report, coalesced_select, coalesced_require_limit, coalesced_dispatch

def test_coalescing_inventory():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalescing_inventory([{'a':1}])==({'a':1},)


def test_coalescing_counts():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalescing_counts(rows)=={('u','t'):2}


def test_coalescing_savings():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalescing_savings(rows)==1


def test_coalesced_payloads():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalesced_payloads(rows)[0]['value']==2


def test_coalesced_merge():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalesced_merge(rows,lambda batch:sum(v['value'] for v in batch))[0]['payload']==3


def test_coalesced_chunk_plan():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert len(coalesced_chunk_plan(rows,batch_size=1))==1


def test_coalesced_report():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalesced_report(rows)=={'input':2,'groups':1,'saved':1}


def test_coalesced_select():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert len(coalesced_select(rows,[('u','t')]))==1


def test_coalesced_require_limit():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert len(coalesced_require_limit(rows,1))==1


def test_coalesced_dispatch():
    rows=[{'recipient':'u','topic':'t','value':1},{'recipient':'u','topic':'t','value':2}]
    assert coalesced_dispatch(rows,lambda r:r['value'],authorize=lambda *a:True)==(2,)
