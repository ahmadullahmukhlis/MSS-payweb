import itertools
from decimal import Decimal
import pytest
from pyweb.collections import collect,Collection,LazyCollection,data_get
from pyweb.strings import Str


def test_pipeline_and_original_unchanged():
    items=collect([1,2,3,4,5])
    assert items.filter(lambda x:x%2).map(lambda x:x*10).reject(lambda x:x==30).all()==[10,50]
    assert items.all()==[1,2,3,4,5]
    assert items.chunk(2).map(lambda c:c.all()).all()==[[1,2],[3,4],[5]]
    assert items.take(2).concat([8]).reverse().all()==[8,2,1]
    assert items.reduce(lambda a,b:a+b,0)==15


def test_dot_paths_and_grouping():
    items=collect([{'team':'a','amount':3},{'team':'b','amount':1},{'team':'a','amount':2}])
    assert items.sort_by('amount').pluck('amount').all()==[1,2,3]
    assert items.group_by('team')['a'].sum('amount')==5
    assert items.unique('team').pluck('team').all()==['a','b']
    assert items.key_by('team')['a']['amount']==2
    assert items.where('missing',None).is_empty()
    assert data_get({'a':[{'b':None}]},'a.0.b',9) is None
    assert data_get({'a':[1]},'a.-1',9)==9
    assert data_get({},'missing',9)==9


def test_aggregates_and_partition():
    c=collect([Decimal('1.1'),Decimal('2.3')])
    assert c.sum()==Decimal('3.4')
    assert c.average()==Decimal('1.7')
    assert c.min()==Decimal('1.1') and c.max()==Decimal('2.3')
    assert collect().average() is None
    assert collect().first(default='none')=='none'
    yes,no=collect([1,2,3]).partition(lambda x:x%2)
    assert yes.all()==[1,3] and no.all()==[2]
    assert c.every(lambda x:x>0) and c.some(lambda x:x>2)


def test_lazy_bounded_infinite_source():
    seen=[]
    def source():
        for n in itertools.count():
            seen.append(n);yield n
    values=LazyCollection(source()).map(lambda x:x*2).take(4)
    assert seen==[]
    assert values.all()==[0,2,4,6] and seen==[0,1,2,3]
    assert values.all()==[]
    assert LazyCollection(range(5)).chunk(2).map(lambda c:c.all()).all()==[[0,1],[2,3],[4]]


def test_invalid_counts():
    for n in (-1,True,1.5):
        with pytest.raises(ValueError):collect([1]).take(n)
    with pytest.raises(ValueError):collect([1]).chunk(0)
    with pytest.raises(ValueError):LazyCollection([1]).chunk(0)


def test_strings_and_unicode():
    assert Str.snake('HTTPServerName')=='http_server_name'
    assert Str.camel('hello_world')=='helloWorld'
    assert Str.studly('hello-world')=='HelloWorld'
    assert Str.kebab('HTTPServer')=='http-server'
    assert Str.slug('سلام دنیا')=='سلام-دنیا'
    assert Str.squish('  a  b\n')=='a b'
    assert Str.before('a:b',':')=='a' and Str.after('a:b',':')=='b'
    assert Str.between('[hello]','[',']')=='hello'
    assert Str.limit('abcdef',3)=='abc…'
    assert Str.starts_with('abc',['x','a']) and Str.ends_with('abc','c')
    assert len(Str.random(64))==64
    with pytest.raises(ValueError):Str.random(0)
