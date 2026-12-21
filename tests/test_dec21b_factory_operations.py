from pyweb.advanced import Factory

def test_raw():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.raw(name='x') == {'name':'x','count':1}

def test_raw_many():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.raw_many(2) == [{'name':'a','count':1}]*2

def test_raw_sequence():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.raw_sequence([{'count':2}]) == [{'name':'a','count':2}]

def test_when():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.when(True,{'count':2}).raw() == {'name':'a','count':2}

def test_unless():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.unless(False,{'count':3}).raw() == {'name':'a','count':3}

def test_without():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.without('count').raw() == {'name':'a'}

def test_only():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.only('count').raw() == {'count':1}

def test_transform():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.transform(lambda values:{**values,'count':4}).raw() == {'name':'a','count':4}

def test_make_repeating():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    assert factory.make_repeating(3,[{'count':2},{'count':3}]) == [{'name':'a','count':2},{'name':'a','count':3},{'name':'a','count':2}]

def test_create_repeating():
    factory=Factory(dict,lambda:{'name':'a','count':1})
    class Session:
        def add_all(self,items): self.items=items
        def flush(self): pass
    session=Session()
    assert factory.create_repeating(session,2,[{'count':9}]) == [{'name':'a','count':9}]*2
