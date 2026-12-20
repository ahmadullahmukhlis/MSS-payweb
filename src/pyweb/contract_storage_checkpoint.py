def _parts(total,parts):
    if type(total) is not int or total<0 or not isinstance(parts,(list,tuple)) or len(parts)>10000:
        raise ValueError("Invalid upload")
    result=[]
    previous=0
    for start,end in sorted(parts):
        if type(start) is not int or type(end) is not int or not previous<=start<end<=total:
            raise ValueError("Invalid or overlapping part")
        result.append((start,end))
        previous=end
    return result
def uploaded_bytes(total,parts):
    return sum(b-a for a,b in _parts(total,parts))
def missing_ranges(total,parts):
    previous=0
    gaps=[]
    for a,b in _parts(total,parts):
        if a>previous:
            gaps.append((previous,a))
        previous=b
    if previous<total:
        gaps.append((previous,total))
    return tuple(gaps)
def upload_complete(total,parts):
    return not missing_ranges(total,parts)
def resume_offset(total,parts):
    gaps=missing_ranges(total,parts)
    return gaps[0][0] if gaps else total
def upload_progress(total,parts):
    uploaded=uploaded_bytes(total,parts)
    return uploaded/total if total else 1.0
