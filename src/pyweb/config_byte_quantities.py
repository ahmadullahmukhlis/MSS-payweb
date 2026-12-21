import re
def byte_quantity(value):
    if type(value) is int and 0<=value<=2**63-1: return value
    if not isinstance(value,str): raise ValueError("Invalid byte quantity")
    m=re.fullmatch(r"([0-9]{1,19})(B|KiB|MiB|GiB|TiB|KB|MB|GB|TB)",value)
    if not m: raise ValueError("Invalid byte quantity")
    units = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4}
    result=int(m[1])*units[m[2]]
    if result>2**63-1: raise ValueError("Quantity exceeds limit")
    return result


def quantity_range(value,*,minimum=0,maximum=2**63-1):
    lo,hi=map(byte_quantity,(minimum,maximum));n=byte_quantity(value)
    if not lo<=n<=hi: raise ValueError('Quantity outside bounds')
    return n


def format_quantity(value,*,binary=True):
    if type(binary) is not bool: raise ValueError('Expected unit flag')
    n=byte_quantity(value);base=1024 if binary else 1000
    units=('B','KiB','MiB','GiB','TiB') if binary else ('B','KB','MB','GB','TB')
    for i in range(4,0,-1):
        if n and n%base**i==0: return f'{n//base**i}{units[i]}'
    return f'{n}B'


def quantity_sum(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected quantities')
    rows=tuple(islice(values,1001))
    if len(rows)>1000: raise ValueError('Quantity count exceeded')
    return byte_quantity(sum(map(byte_quantity,rows)))


def quantity_remaining(maximum,used):
    return max(0,byte_quantity(maximum)-byte_quantity(used))


def quantity_fits(maximum,used,requested):
    return byte_quantity(used)+byte_quantity(requested)<=byte_quantity(maximum)


def quantity_fields(values,fields):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid quantity fields')
    return {k:byte_quantity(values[k]) for k in fields}


def quantity_chunks(value,chunk_size):
    n,step=map(byte_quantity,(value,chunk_size))
    if not step: raise ValueError('Positive chunk required')
    return -(-n//step)


def quantity_align(value,block_size,*,up=True):
    if type(up) is not bool: raise ValueError('Invalid direction')
    n,step=map(byte_quantity,(value,block_size))
    if not step: raise ValueError('Positive block required')
    return byte_quantity((-(-n//step) if up else n//step)*step)


def quantity_ratio(used,total):
    from fractions import Fraction
    n,d=map(byte_quantity,(used,total))
    return Fraction(n,d) if d else None


def quantity_partition(value,parts):
    n=byte_quantity(value)
    if type(parts) is not int or not 1<=parts<=10000: raise ValueError('Invalid partition count')
    q,rem=divmod(n,parts)
    return tuple(q+(i<rem) for i in range(parts))


def quantity_difference(left,right):
    a,b=map(byte_quantity,(left,right))
    if b>a: raise ValueError('Negative quantity')
    return a-b


def quantity_multiply(value,count):
    if type(count) is not int or count<0: raise ValueError('Invalid multiplier')
    return byte_quantity(byte_quantity(value)*count)


def quantity_split(value,*,block_size):
    n,b=map(byte_quantity,(value,block_size))
    if not b: raise ValueError('Positive block required')
    return divmod(n,b)


def quantity_percentage(value,basis_points):
    if type(basis_points) is not int or not 0<=basis_points<=10000: raise ValueError('Invalid percentage')
    return byte_quantity(value)*basis_points//10000


def quantity_budget_report(maximum,used,requested=0):
    a,b,c=map(byte_quantity,(maximum,used,requested))
    return {'maximum':a,'used':b,'requested':c,'remaining':max(0,a-b-c),'fits':b+c<=a}


def quantity_require_budget(maximum,used,requested=0):
    row=quantity_budget_report(maximum,used,requested)
    if not row['fits']: raise ValueError('Byte budget exceeded')
    return row


def quantity_budget_fields(values,limits):
    if not isinstance(values,dict) or not isinstance(limits,dict) or values.keys()!=limits.keys() or len(values)>1000: raise ValueError('Invalid fields')
    return {k:quantity_require_budget(limits[k],values[k]) for k in values}


def quantity_transfer_seconds(value,bytes_per_second):
    from fractions import Fraction
    n,s=map(byte_quantity,(value,bytes_per_second))
    if not s: raise ValueError('Positive rate required')
    return Fraction(n,s)


def quantity_allocation(maximum,requests):
    if not isinstance(requests,dict) or len(requests)>1000: raise ValueError('Invalid requests')
    remaining=byte_quantity(maximum);result={}
    for k,v in requests.items():
        n=byte_quantity(v);quantity_require_budget(remaining,n);result[k]=n;remaining-=n
    return {'allocated':result,'remaining':remaining}


def quantity_parse_config(values,defaults,*,maximums=None):
    if not isinstance(values,dict) or not isinstance(defaults,dict) or not values.keys()<=defaults.keys() or len(defaults)>1000: raise ValueError('Invalid config')
    limits={} if maximums is None else maximums
    if not isinstance(limits,dict) or not limits.keys()<=defaults.keys(): raise ValueError('Invalid limits')
    return {k:quantity_range(values.get(k,v),maximum=limits.get(k,2**63-1)) for k,v in defaults.items()}

def quantity_minimum(*values):
    if not 1<=len(values)<=1000: raise ValueError('Invalid quantities')
    return min(map(byte_quantity,values))

def quantity_maximum(*values):
    if not 1<=len(values)<=1000: raise ValueError('Invalid quantities')
    return max(map(byte_quantity,values))

def quantity_clamp(value,*,minimum=0,maximum=2**63-1):
    lo,hi=map(byte_quantity,(minimum,maximum))
    if lo>hi: raise ValueError('Reversed quantity bounds')
    return min(hi,max(lo,byte_quantity(value)))

def quantity_average(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=1000: raise ValueError('Invalid quantities')
    from fractions import Fraction
    return Fraction(sum(map(byte_quantity,values)),len(values))

def quantity_chunk_sizes(value,chunk_size,*,maximum=10000):
    n,step=map(byte_quantity,(value,chunk_size))
    if not step or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid chunk policy')
    count=quantity_chunks(n,step)
    if count>maximum: raise ValueError('Chunk count exceeded')
    return tuple(min(step,n-i*step) for i in range(count))

def quantity_block_waste(value,block_size):
    n=byte_quantity(value)
    return quantity_align(n,block_size)-n

def quantity_overage(maximum,used,requested=0):
    a,b,c=map(byte_quantity,(maximum,used,requested))
    return max(0,b+c-a)

def quantity_required_rate(value,seconds):
    from fractions import Fraction
    if type(seconds) is not int or seconds<=0: raise ValueError('Invalid transfer duration')
    return Fraction(byte_quantity(value),seconds)

def quantity_budget_utilization(maximum,used):
    return quantity_ratio(used,maximum)

def quantity_weighted_partition(value,weights):
    if not isinstance(weights,(tuple,list)) or not 1<=len(weights)<=1000 or any(type(w) is not int or not 0<w<=10**9 for w in weights): raise ValueError('Invalid allocation weights')
    n=byte_quantity(value);total=sum(weights);parts=[divmod(n*w,total) for w in weights];result=[q for q,_ in parts];remaining=n-sum(result)
    for i in sorted(range(len(parts)),key=lambda i:(-parts[i][1],i))[:remaining]: result[i]+=1
    return tuple(result)
