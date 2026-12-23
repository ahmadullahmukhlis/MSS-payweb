from datetime import date
from decimal import Decimal
from uuid import UUID
import pytest
from pyweb import api_filter_schema as f

def test_typed_filter_parsers():
    schema = {"n":f.integer_filter(minimum=0),"flag":f.boolean_filter(),"status":f.choice_filter(["open","closed"]),
              "q":f.text_filter(maximum=10),"date":f.date_filter(),"id":f.uuid_filter(),
              "price":f.decimal_filter(minimum=Decimal("0")),"ids":f.csv_filter(f.integer_filter()),
              "range":f.range_filter(f.integer_filter()),"optional":f.nullable_filter(f.integer_filter())}
    result = f.parse_filters({"n":"2","flag":"false","status":"open","q":" abc ","date":"2026-12-23",
        "id":"12345678-1234-4234-8234-123456789abc","price":"1.25","ids":"1,2","range":"2..4","optional":"null"},schema)
    assert result == {"n":2,"flag":False,"status":"open","q":"abc","date":date(2026,12,23),
        "id":UUID("12345678-1234-4234-8234-123456789abc"),"price":Decimal("1.25"),"ids":(1,2),"range":(2,4),"optional":None}
    for key,value in [("n","-1"),("flag","yes"),("status","unknown"),("q","  "),("date","20261223"),("id","abc"),("price","NaN"),("ids","1,,2"),("range","4..2"),("optional","invalid")]:
        with pytest.raises(ValueError):
            f.parse_filters({key:value},schema)
