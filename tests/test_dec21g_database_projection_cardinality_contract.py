import pytest
from unittest.mock import patch

@pytest.fixture
def scenario():
    q=object();rows=[{'id':1},{'id':2}]
    with patch('pyweb.database_projection_cardinality.project',return_value=rows): yield q,rows

from pyweb.database_projection_cardinality import at_least, exactly, at_most, nonempty_projection, projection_values, projection_index, projection_transform, projection_require_unique, projection_require_nonnull, cardinality_report

def test_at_least(scenario):
    q,rows=scenario
    assert at_least(q,['id'],2)==rows


def test_exactly(scenario):
    q,rows=scenario
    assert exactly(q,['id'],2)==rows


def test_at_most(scenario):
    q,rows=scenario
    assert at_most(q,['id'],2)==rows


def test_nonempty_projection(scenario):
    q,rows=scenario
    assert nonempty_projection(q,['id'])==rows


def test_projection_values(scenario):
    q,rows=scenario
    assert projection_values(q,'id')==(1,2)


def test_projection_index(scenario):
    q,rows=scenario
    assert projection_index(q,'id',[])=={1:{},2:{}}


def test_projection_transform(scenario):
    q,rows=scenario
    assert projection_transform(q,['id'],lambda r:r['id']*2)==(2,4)


def test_projection_require_unique(scenario):
    q,rows=scenario
    assert projection_require_unique(q,['id'],key='id')==rows


def test_projection_require_nonnull(scenario):
    q,rows=scenario
    assert projection_require_nonnull(q,['id'])==rows


def test_cardinality_report(scenario):
    q,rows=scenario
    assert cardinality_report(q,['id'])['count']==2
