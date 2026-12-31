from unittest.mock import Mock, PropertyMock

import pytest

from pyweb.accounts import _execute_mutation, _mutation_count


def test_mutation_count_closes_result():
    session = Mock()
    result = session.execute.return_value
    result.rowcount = 2
    statement = object()
    assert _mutation_count(session, statement) == 2
    session.execute.assert_called_once_with(statement)
    result.close.assert_called_once_with()


def test_mutation_count_closes_result_if_rowcount_fails():
    session = Mock()
    result = session.execute.return_value
    type(result).rowcount = PropertyMock(side_effect=RuntimeError("unavailable"))
    with pytest.raises(RuntimeError, match="unavailable"):
        _mutation_count(session, object())
    result.close.assert_called_once_with()


def test_execute_mutation_closes_result_without_reading_rowcount():
    session = Mock()
    result = session.execute.return_value
    type(result).rowcount = PropertyMock(side_effect=AssertionError("unexpected rowcount"))
    statement = object()
    _execute_mutation(session, statement)
    session.execute.assert_called_once_with(statement)
    result.close.assert_called_once_with()
