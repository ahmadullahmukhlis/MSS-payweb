from pyweb.database_query_projection_budget import project_grouped,project_distinct,project_counts,project_sum,project_min,project_max,project_average,project_index,project_nonnull_values,project_tuples

def test_project_grouped():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_grouped(None,'group',['qty'])=={'a':[{'qty':2},{'qty':3}],'b':[{'qty':None}]}

def test_project_distinct():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_distinct(None,'group')==('a','b')

def test_project_counts():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_counts(None,'group')=={'a':2,'b':1}

def test_project_sum():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_sum(None,'qty')==5

def test_project_min():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_min(None,'qty')==2

def test_project_max():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_max(None,'qty')==3

def test_project_average():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_average(None,'qty')==2.5

def test_project_index():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_index(None,'id',['qty'])[2]=={'qty':3}

def test_project_nonnull_values():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_nonnull_values(None,'qty')==(2,3)

def test_project_tuples():
    from unittest.mock import patch
    rows=[{'id':1,'group':'a','qty':2},{'id':2,'group':'a','qty':3},{'id':3,'group':'b','qty':None}]
    with patch('pyweb.database_query_projection_budget.projection_names',side_effect=lambda q,c:tuple(c)), patch('pyweb.database_query_projection_budget.project',side_effect=lambda q,c,**kw:[{k:r[k] for k in c} for r in rows]):
        assert project_tuples(None,['id','qty'])==((1,2),(2,3),(3,None))
