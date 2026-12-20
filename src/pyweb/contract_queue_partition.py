import hashlib

def _key(key):
    if not isinstance(key,str) or not key or len(key)>1024:
        raise ValueError("Invalid key")
    return key.encode("utf-8")

def partition_for(key,count):
    if type(count) is not int or not 1<=count<=4096:
        raise ValueError("Invalid partition count")
    return int.from_bytes(hashlib.sha256(_key(key)).digest()[:8],"big")%count

def partition_jobs(keys,count):
    if not isinstance(keys,(tuple,list)) or len(keys)>10000:
        raise ValueError("Invalid jobs")
    if type(count) is not int or not 1<=count<=4096:
        raise ValueError("Invalid partition count")
    result=[[] for _ in range(count)]
    for key in keys:
        result[partition_for(key,count)].append(key)
    return tuple(tuple(x) for x in result)

def partition_loads(keys,count):
    return tuple(map(len,partition_jobs(keys,count)))

def busiest_partition(keys,count):
    loads=partition_loads(keys,count)
    return max(range(count),key=loads.__getitem__)

def same_partition(left,right,count):
    return partition_for(left,count)==partition_for(right,count)
