from collections import Counter
def _items(items):
    if not isinstance(items,(list,tuple)) or len(items)>10000 or any(not isinstance(x,str) or not x for x in items):
        raise ValueError("Invalid failure categories")
    return items
def failure_counts(items):
    return dict(Counter(_items(items)))
def most_common_failure(items):
    counts=failure_counts(items)
    return min(counts,key=lambda x:(-counts[x],x)) if counts else None
def failure_categories(items):
    return tuple(sorted(failure_counts(items)))
def category_fraction(items,category):
    counts=failure_counts(items)
    return counts.get(category,0)/len(items) if items else 0.0
def repeated_failures(items):
    return tuple(sorted(k for k,v in failure_counts(items).items() if v>1))
