from pyweb.csv_records import filter_records, sort_records, column_values, distinct_records, group_records, with_column, drop_columns, fill_missing, trim_columns, record_header

def test_filter_records():
    assert filter_records([{'x':1},{'x':2}],lambda r:r['x']>1) == [{'x':2}]

def test_sort_records():
    assert sort_records([{'x':2},{'x':1}],'x') == [{'x':1},{'x':2}]

def test_column_values():
    assert column_values([{'x':1},{'x':2}],'x') == [1,2]

def test_distinct_records():
    assert distinct_records([{'x':1},{'x':1}],['x']) == [{'x':1}]

def test_group_records():
    assert group_records([{'x':'a','y':1}],'x') == {'a':[{'x':'a','y':1}]}

def test_with_column():
    assert with_column([{'x':2}],'y',lambda r:r['x']*2) == [{'x':2,'y':4}]

def test_drop_columns():
    assert drop_columns([{'x':1,'y':2}],['x']) == [{'y':2}]

def test_fill_missing():
    assert fill_missing([{'x':1}],{'x':0,'y':2}) == [{'x':1,'y':2}]

def test_trim_columns():
    assert trim_columns([{'x':' a ','y':' b '}],['x']) == [{'x':'a','y':' b '}]

def test_record_header():
    assert record_header([{'x':1},{'y':2,'x':3}]) == ('x','y')
