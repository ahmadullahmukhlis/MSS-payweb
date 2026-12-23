import pytest
from pyweb.collection_external_sort import external_sort
from pyweb.collections import LazyCollection


@pytest.mark.parametrize("descending",[False,True])
def test_stability_across_runs(tmp_path,descending):
    records=[{"rank":2,"id":"a"},{"rank":1,"id":"b"},{"rank":2,"id":"c"},{"rank":1,"id":"d"}]
    with external_sort(LazyCollection(iter(records)),key="rank",descending=descending,
                       chunk_size=1,scratch=tmp_path) as rows:
        assert list(rows)==sorted(records,key=lambda r:r["rank"],reverse=descending)
    assert list(tmp_path.iterdir())==[]


def test_early_close_and_input_close(tmp_path):
    closed=[]
    def source():
        try:
            yield from range(100)
        finally:
            closed.append(True)
    with external_sort(source(),chunk_size=10,scratch=tmp_path) as rows:
        assert next(rows)==0
        assert list(tmp_path.iterdir())
    assert closed==[True] and list(tmp_path.iterdir())==[]


@pytest.mark.parametrize("rows,options",[
    ([1,2,3],{"max_items":2}),
    ([1,2,3],{"chunk_size":1,"max_runs":2}),
    (["x"*200],{"max_record_bytes":40}),
    ([1,2,3],{"max_spill_bytes":10}),
    ([1,"a"],{}),
    ([float("nan")],{}),
])
def test_rejections_cleanup(tmp_path,rows,options):
    with pytest.raises(ValueError):
        with external_sort(rows,scratch=tmp_path,**options):
            pytest.fail("invalid input admitted")
    assert list(tmp_path.iterdir())==[]


def test_empty_and_text(tmp_path):
    with external_sort([],scratch=tmp_path) as rows:
        assert list(rows)==[]
    with external_sort(["é","b","a"],chunk_size=1,scratch=tmp_path) as rows:
        assert list(rows)==["a","b","é"]


def test_fluent_lazy_collection(tmp_path):
    with LazyCollection(iter([3,1,2])).external_sort(chunk_size=1,scratch=tmp_path) as rows:
        assert list(rows)==[1,2,3]
