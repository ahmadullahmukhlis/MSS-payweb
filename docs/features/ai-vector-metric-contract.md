# Add ai vector metric contract

API module: `pyweb.ai_vector_unit_normalization`.

- `vector_values(vector,*,dimension)`
- `vector_norm(vector,*,dimension)`
- `vector_dot(left,right,*,dimension)`
- `euclidean_distance(left,right,*,dimension)`
- `cosine_distance(left,right,*,dimension)`
- `vector_centroid(vectors,*,dimension,maximum=1000)`
- `normalized_centroid(vectors,*,dimension,maximum=1000)`
- `normalize_batch(vectors,*,dimension,maximum=1000)`
- `cosine_ranking(query,records,*,dimension,limit=10)`
- `is_unit_vector(vector,*,dimension,tolerance=1e-9)`

See regression tests for usage. CI execution pending.
