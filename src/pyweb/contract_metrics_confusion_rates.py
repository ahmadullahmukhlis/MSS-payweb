def _counts(tp,fp,tn,fn):
    if any(type(n) is not int or not 0<=n<2**63 for n in (tp,fp,tn,fn)):
        raise ValueError("Invalid counts")
def false_positive_rate(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return fp/(fp+tn) if fp+tn else None
def false_negative_rate(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return fn/(fn+tp) if fn+tp else None
def negative_predictive_value(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    return tn/(tn+fn) if tn+fn else None
def error_rate(tp,fp,tn,fn):
    _counts(tp,fp,tn,fn)
    total=tp+fp+tn+fn
    return (fp+fn)/total if total else None
def balanced_accuracy(tp,fp,tn,fn):
    a=false_positive_rate(tp,fp,tn,fn)
    b=false_negative_rate(tp,fp,tn,fn)
    return 1-(a+b)/2 if a is not None and b is not None else None
