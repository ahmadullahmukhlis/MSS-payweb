def _counts(tp,fp,tn,fn):
    if any(type(v) is not int or not 0<=v<2**63 for v in (tp,fp,tn,fn)):
        raise ValueError("Invalid counts")

def accuracy(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    total=tp+fp+tn+fn
    return (tp+tn)/total if total else 0.0

def precision(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return tp/(tp+fp) if tp+fp else 0.0

def recall(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return tp/(tp+fn) if tp+fn else 0.0

def specificity(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return tn/(tn+fp) if tn+fp else 0.0

def f1_score(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0
