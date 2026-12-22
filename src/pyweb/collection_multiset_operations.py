from collections import Counter

def bag_counts(items):
    return Counter(items)


def bag_intersection(a,b):
    return list((Counter(a)&Counter(b)).elements())


def bag_union(a,b):
    return list((Counter(a)|Counter(b)).elements())


def bag_difference(a,b):
    return list((Counter(a)-Counter(b)).elements())


def bag_sum(a,b):
    return list((Counter(a)+Counter(b)).elements())


def bag_equal(a,b):
    return Counter(a)==Counter(b)


def bag_contains(a,b):
    return not (Counter(b)-Counter(a))


def bag_disjoint(a,b):
    return not (Counter(a)&Counter(b))


def bag_symmetric_difference(a,b):
    return bag_difference(a,b)+bag_difference(b,a)


def bag_duplicates(items):
    return {key:n for key,n in Counter(items).items() if n>1}
