from itertools import repeat
from sqlalchemy import table,column
import pytest
from pyweb.orm_relation_batch_fetch import fetch_related

def test_invalid_inventory_before_io():
    source=table("items",column("parent"))
    with pytest.raises(ValueError):list(fetch_related(None,source,source.c.parent,repeat(1),maximum=2))
    with pytest.raises(ValueError):list(fetch_related(None,source,source.c.parent,"abc"))
    with pytest.raises(ValueError):list(fetch_related(None,source,table("other",column("parent")).c.parent,[1]))
    assert list(fetch_related(None,source,source.c.parent,[]))==[]
