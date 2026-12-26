from pyweb.orm_query_explain_sqlite import plan_summary

def test_primary_key_search():
    report=plan_summary([{"detail":"SEARCH items USING INTEGER PRIMARY KEY (rowid=?)"},{"detail":"SEARCH other USING PRIMARY KEY (id=?)"},{"detail":"SCAN logs"}])
    assert report["index_searches"]==2
    assert report["full_scans"]==1
    assert report["indexes"]==()
