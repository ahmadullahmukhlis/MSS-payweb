"""Real Redis integration; run only on disposable test Redis."""
import os
import secrets
import redis
from pyweb.cache_atomic import AtomicCache


def main():
    url=os.environ['PYWEB_TEST_REDIS_URL']
    namespace='ci-'+secrets.token_hex(12)
    with redis.Redis.from_url(url,decode_responses=True) as one, redis.Redis.from_url(url,decode_responses=True) as two:
        a=AtomicCache(one,namespace=namespace);b=AtomicCache(two,namespace=namespace)
        lock=a.lock('job',30)
        assert lock and b.lock('job',30) is None
        assert lock.renew(30) and lock.release()
        newer=b.lock('job',30)
        assert newer and not lock.release() and not lock.renew(30)
        assert a.lock('job',30) is None and newer.release()
        a.tags('orders','users').put('both',{'amount':1})
        a.tags('orders').put('order',2)
        a.tags('users').put('user',3)
        assert b.tags('users','orders').get('both')=={'amount':1}
        b.tags('orders').flush()
        assert a.tags('orders','users').get('both') is None
        assert a.tags('orders').get('order') is None
        assert a.tags('users').get('user')==3
        a.tags('orders').put('order',4)
        assert b.tags('orders').get('order')==4
        # Losing a tag generation must not make old entries visible again.
        one.delete(*a.tags('users')._tags)
        assert b.tags('users').get('user') is None
        a.tags('users').put('new',5)
        assert b.tags('users').get('user') is None
        assert b.tags('users').get('new')==5
    print('PASS: Redis ownership, stale-lock protection, tagged invalidation and generation loss')


if __name__=='__main__':main()
