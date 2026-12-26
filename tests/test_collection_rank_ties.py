from fractions import Fraction
from pyweb.collection_rank_ties import *

def test_competition(): assert rank_rows([2,1,1])==((1,1),(1,1),(2,3))
def test_dense(): assert dense_rank([1,1,2])[-1]==(2,2)
def test_ordinal(): assert ordinal_rank([1,1])==((1,1),(1,2))
def test_average(): assert average_rank([1,1])[0]==(1,Fraction(3,2))
def test_modified(): assert modified_rank([1,1])[0]==(1,2)
def test_percent(): assert percent_rank([1,2])==((1,0),(2,1))
def test_cumulative(): assert cumulative_distribution([1,1,2])[0]==(1,Fraction(2,3))
def test_top(): assert top_with_ties([2,3,3,1],1)==(3,3)
def test_groups(): assert tie_groups([2,1,1])==((1,1),(2,))
def test_original(): assert rank_original_order([2,1,1])==(3,1,1)
