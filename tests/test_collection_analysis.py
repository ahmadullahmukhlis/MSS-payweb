import pytest
from pyweb.collection_analysis import *

def test_frequencies():
    assert frequencies('aba')=={'a':2,'b':1}

def test_duplicates():
    assert duplicates([1,1,2])==[1]

def test_unique_by():
    assert unique_by(['A','a','B'],str.lower)==['A','B']

def test_group_by():
    assert group_by([1,2,3],lambda x:x%2)=={1:[1,3],0:[2]}

def test_index_by():
    assert index_by(['a','bb'],len)=={1:'a',2:'bb'}

def test_partition():
    assert partition([1,2,3],lambda x:x>1)==([2,3],[1])

def test_sliding():
    assert sliding([1,2,3],2)==[[1,2],[2,3]]

def test_running_total():
    assert list(running_total([1,2,3]))==[1,3,6]

def test_pairwise_difference():
    assert list(pairwise_difference([1,4,2]))==[3,-2]

def test_zip_strict():
    assert zip_strict([1],[2])==[(1,2)]

def test_take_until():
    assert list(take_until([1,2,3],lambda x:x==2))==[1]

def test_mode_all():
    assert mode_all([1,2,1,2,3])==[1,2]
