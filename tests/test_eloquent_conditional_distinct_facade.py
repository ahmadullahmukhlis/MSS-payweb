from pyweb.eloquent import EloquentModel


def test_entrypoints_present():
    assert callable(EloquentModel.conditional_counts)
    assert callable(EloquentModel.conditional_metrics)
    assert callable(EloquentModel.conditional_sums)
    assert callable(EloquentModel.conditional_averages)
    assert callable(EloquentModel.conditional_non_null_counts)
    assert callable(EloquentModel.conditional_ranges)
    assert callable(EloquentModel.conditional_percentages)
    assert callable(EloquentModel.conditional_count_gate)
