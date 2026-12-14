import pytest

from pyweb.collections import Collection, LazyCollection


@pytest.mark.parametrize('factory', [Collection, LazyCollection])
def test_exact_match_and_missing(factory):
    assert factory([None]).sole() is None
    assert factory([1, 2, 3]).first_or_fail(lambda x: x > 1) == 2
    assert factory([1, 2, 3]).sole(lambda x: x == 2) == 2
    with pytest.raises(LookupError):
        factory([]).first_or_fail()
    with pytest.raises(LookupError):
        factory([1]).sole(lambda x: x > 1)
    with pytest.raises(ValueError, match='Multiple'):
        factory([1, 2]).sole()


def test_lazy_lookup_stops_without_consuming_the_remaining_stream():
    values = LazyCollection(iter([1, 2, 3, 4]))
    assert values.first_or_fail(lambda x: x == 2) == 2
    assert values.all() == [3, 4]
    values = LazyCollection(iter([1, 2, 3]))
    with pytest.raises(ValueError):
        values.sole()
    assert values.all() == [3]


def test_sliding_median_zip_and_immutability():
    values = Collection([1, 2, 3, 4, 5])
    assert [window.all() for window in values.sliding(3, 2)] == [[1, 2, 3], [3, 4, 5]]
    assert values.sliding(6).all() == []
    assert values.median() == 3
    assert Collection([{'n': 2}, {'n': 4}]).median('n') == 3
    assert Collection().median() is None
    assert values.zip('ab').all() == [(1, 'a'), (2, 'b')]
    with pytest.raises(ValueError):
        values.zip('ab', strict=True)
    for invalid in (0, -1, True):
        with pytest.raises(ValueError):
            values.sliding(invalid)
        with pytest.raises(ValueError):
            values.sliding(2, invalid)
    assert values.all() == [1, 2, 3, 4, 5]
