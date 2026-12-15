from pyweb.collections import collect
def test_collection_pipe():
    collection=collect([1,2,3])
    assert collection.pipe(lambda items:items.sum())==6
    assert collection.pipe(lambda items:items.map(lambda value:value*2)).all()==[2,4,6]
    assert collection.all()==[1,2,3]
