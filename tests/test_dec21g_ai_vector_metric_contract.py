from pyweb.ai_vector_unit_normalization import vector_values, vector_norm, vector_dot, euclidean_distance, cosine_distance, vector_centroid, normalized_centroid, normalize_batch, cosine_ranking, is_unit_vector

def test_vector_values():
    assert vector_values([1,2],dimension=2)==(1,2)


def test_vector_norm():
    assert vector_norm([3,4],dimension=2)==5


def test_vector_dot():
    assert vector_dot([1,2],[3,4],dimension=2)==11


def test_euclidean_distance():
    assert euclidean_distance([0,0],[3,4],dimension=2)==5


def test_cosine_distance():
    assert cosine_distance([1,0],[0,1],dimension=2)==1


def test_vector_centroid():
    assert vector_centroid([[1,2],[3,4]],dimension=2)==[2,3]


def test_normalized_centroid():
    assert normalized_centroid([[1,0],[2,0]],dimension=2)==[1,0]


def test_normalize_batch():
    assert normalize_batch([[2,0]],dimension=2)==([1,0],)


def test_cosine_ranking():
    assert cosine_ranking([1,0],{'a':[0,1],'b':[1,0]},dimension=2)[0]==('b',1)


def test_is_unit_vector():
    assert is_unit_vector([1,0],dimension=2)
