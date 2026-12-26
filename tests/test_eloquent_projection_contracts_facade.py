from pyweb.eloquent import EloquentModel


def test_entrypoints_present():
    assert callable(EloquentModel.projection_contract_records)
    assert callable(EloquentModel.projection_named)
    assert callable(EloquentModel.projection_contract_report)
