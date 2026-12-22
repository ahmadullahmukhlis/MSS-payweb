import math,pytest
from pyweb.ai_vector_unit_normalization import *
def test_weights():assert vector_weights([1,3],2)==(.25,.75)
def test_centroid():assert weighted_centroid([[0,0],[4,0]],[1,3],dimension=2)==[3,0]
def test_unit():assert weighted_unit_centroid([[1,0],[2,0]],[1,1],dimension=2)==[1,0]
def test_scale():assert vector_scale([1,2],2,dimension=2)==[2,4]
def test_add():assert vector_add([1,2],[2,1],dimension=2)==[3,3]
def test_subtract():assert vector_subtract([1,2],[1,1],dimension=2)==[0,1]
def test_projection():assert vector_projection([2,3],[1,0],dimension=2)==[2,0]
def test_residual():assert vector_residual([2,3],[1,0],dimension=2)==[0,3]
def test_interpolate():assert vector_interpolate([0,0],[2,2],.5,dimension=2)==[1,1]
def test_angle():assert vector_angle([1,0],[0,1],dimension=2)==pytest.approx(math.pi/2)
