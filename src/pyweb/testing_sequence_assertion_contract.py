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
