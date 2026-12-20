import unicodedata

def query_terms(text):
    if not isinstance(text,str) or len(text)>16384:
        raise ValueError("Invalid query")
    return tuple(unicodedata.normalize("NFKC",text).casefold().split())

def unique_terms(text):
    return tuple(dict.fromkeys(query_terms(text)))

def shared_terms(left,right):
    right=set(query_terms(right))
    return tuple(t for t in unique_terms(left) if t in right)

def missing_terms(query,document):
    present=set(query_terms(document))
    return tuple(t for t in unique_terms(query) if t not in present)

def query_coverage(query,document):
    terms=unique_terms(query)
    return len(shared_terms(query,document))/len(terms) if terms else 0.0
