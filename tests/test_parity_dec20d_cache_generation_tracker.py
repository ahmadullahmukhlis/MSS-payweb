from concurrent.futures import ThreadPoolExecutor
from pyweb.cache_generation_tracker import GenerationTracker

def test_atomic_generation():
    tracker=GenerationTracker()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda _:tracker.advance_if_current("orders",0),range(16)))
    assert results.count(1)==1
    assert results.count(None)==15
    assert tracker.current("orders")==1
