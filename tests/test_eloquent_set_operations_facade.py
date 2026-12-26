from pyweb.eloquent import EloquentModel


def test_entrypoints_present():
    assert callable(EloquentModel.union_records)
    assert callable(EloquentModel.intersect_records)
    assert callable(EloquentModel.except_records)
    assert callable(EloquentModel.set_query_overlap)
