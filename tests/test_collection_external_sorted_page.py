import pytest
from pyweb.collection_external_sort import external_sorted_page

def test_stable_pages(tmp_path):
    rows=[{"k":2,"id":1},{"k":1,"id":2},{"k":2,"id":3},{"k":1,"id":4}]
    report=external_sorted_page(rows,key="k",page=2,per_page=2,chunk_size=1,scratch=tmp_path)
    assert [row["id"] for row in report["items"]]==[1,3]
    assert report["total"]==4 and report["last_page"]==2
    assert report["has_previous"] and not report["has_next"]
    assert not list(tmp_path.iterdir())
    assert external_sorted_page([],scratch=tmp_path)["items"]==[]
    with pytest.raises(ValueError):external_sorted_page([],page=True)
