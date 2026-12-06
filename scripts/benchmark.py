"""Reproducible local ASGI microbenchmark, not a network load test."""
import argparse,json,statistics,time,platform
from fastapi.testclient import TestClient
from pyweb import Application,Router

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--requests',type=int,default=1000);args=parser.parse_args()
    if not 20<=args.requests<=100000:parser.error('Choose 20–100000 requests')
    router=Router()
    @router.get('/health')
    def health():return {'status':'ok'}
    times=[]
    with TestClient(Application(router)) as c:
        for _ in range(20):c.get('/health').raise_for_status()
        start=time.perf_counter()
        for _ in range(args.requests):
            before=time.perf_counter();c.get('/health').raise_for_status();times.append((time.perf_counter()-before)*1000)
        elapsed=time.perf_counter()-start
    print(json.dumps({'python':platform.python_version(),'platform':platform.system(),'requests':args.requests,'seconds':round(elapsed,3),'requests_per_second':round(args.requests/elapsed,1),'p50_ms':round(statistics.median(times),3),'p95_ms':round(sorted(times)[int(.95*(len(times)-1))],3),'scope':'single-threaded in-process TestClient, no real network or database'},indent=2))
if __name__=='__main__':main()
