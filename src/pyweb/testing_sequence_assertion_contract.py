from collections import Counter
from itertools import pairwise

def assert_sequence_equal(actual,expected):
    if list(actual)!=list(expected): raise AssertionError('Sequences differ')


def assert_sequence_prefix(actual,prefix):
    actual,prefix=list(actual),list(prefix)
    if actual[:len(prefix)]!=prefix: raise AssertionError('Prefix differs')


def assert_sequence_suffix(actual,suffix):
    actual,suffix=list(actual),list(suffix)
    if suffix and actual[-len(suffix):]!=suffix: raise AssertionError('Suffix differs')


def assert_sequence_subsequence(actual,expected):
    it=iter(actual)
    for target in expected:
        if not any(item==target for item in it): raise AssertionError('Subsequence missing')


def assert_sequence_multiset(actual,expected):
    if Counter(actual)!=Counter(expected): raise AssertionError('Multisets differ')


def assert_sequence_distinct(actual):
    seen=set()
    for item in actual:
        if item in seen: raise AssertionError('Duplicate item')
        seen.add(item)


def assert_sequence_length(actual,length):
    if sum(1 for _ in actual)!=length: raise AssertionError('Length differs')


def assert_sequence_ordered(actual,key=lambda x:x,reverse=False):
    for a,b in pairwise(map(key,actual)):
        if (a<b if reverse else a>b): raise AssertionError('Sequence out of order')


def assert_sequence_all(actual,predicate):
    if not all(predicate(x) for x in actual): raise AssertionError('Predicate failed')


def assert_sequence_disjoint(actual,other):
    if set(actual).intersection(other): raise AssertionError('Unexpected overlap')

def assert_sequence_contiguous(actual,expected,*,step=1):
    if type(step) is not int or step==0 or type(expected) is not int: raise ValueError("Invalid progression")
    for i,value in enumerate(actual):
        if type(value) is not int or value!=expected+i*step: raise AssertionError("Sequence progression differs")

def assert_sequence_strict_order(actual,*,key=lambda x:x,reverse=False):
    if type(reverse) is not bool or not callable(key): raise ValueError("Invalid order policy")
    for a,b in pairwise(map(key,actual)):
        if not (a>b if reverse else a<b): raise AssertionError("Sequence is not strictly ordered")

def assert_sequence_occurrences(actual,target,count):
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    if sum(item==target for item in actual)!=count: raise AssertionError("Occurrence count differs")

def assert_sequence_exactly_one(actual,predicate):
    if not callable(predicate): raise TypeError("Predicate required")
    matches=0
    for row in actual:
        result=predicate(row)
        if type(result) is not bool: raise TypeError("Expected boolean predicate")
        matches+=result
        if matches>1: raise AssertionError("Multiple matching items")
    if matches!=1: raise AssertionError("No matching item")

def assert_sequence_chunks(chunks,expected,*,maximum):
    if type(maximum) is not int or maximum<1: raise ValueError("Invalid chunk limit")
    from itertools import chain,islice
    def checked():
        for chunk in chunks:
            rows=tuple(islice(chunk,maximum+1))
            if not 1<=len(rows)<=maximum: raise AssertionError("Invalid chunk size")
            yield rows
    assert_sequence_equal(chain.from_iterable(checked()),expected)

def assert_sequence_unique_by(actual,key):
    if not callable(key): raise TypeError("Expected key function")
    assert_sequence_distinct(map(key,actual))

def assert_sequence_partition(original,*parts):
    from itertools import chain
    assert_sequence_multiset(original,chain.from_iterable(parts))

def assert_sequence_interleaving(actual,left,right):
    from itertools import zip_longest
    missing=object()
    expected=[v for pair in zip_longest(left,right,fillvalue=missing) for v in pair if v is not missing]
    assert_sequence_equal(actual,expected)

def assert_sequence_bounded(actual,*,minimum=0,maximum=1000):
    from itertools import islice
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError("Invalid bounds")
    count=sum(1 for _ in islice(actual,maximum+1))
    if not minimum<=count<=maximum: raise AssertionError("Sequence length outside bounds")

def assert_sequence_transition(actual,allowed):
    for left,right in pairwise(actual):
        if right not in allowed.get(left,()): raise AssertionError("Invalid state transition")
