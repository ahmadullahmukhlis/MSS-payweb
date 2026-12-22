from difflib import SequenceMatcher

def sequence_changes(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).get_opcodes()


def sequence_similarity(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).ratio()


def sequence_insertions(a,b):
    return [list(b[j:k]) for tag,_,__,j,k in sequence_changes(a,b) if tag=='insert']


def sequence_deletions(a,b):
    return [list(a[i:j]) for tag,i,j,_,__ in sequence_changes(a,b) if tag=='delete']


def sequence_replacements(a,b):
    return [(list(a[i:j]),list(b[k:l])) for tag,i,j,k,l in sequence_changes(a,b) if tag=='replace']


def sequence_equal_blocks(a,b):
    return [list(a[i:j]) for tag,i,j,_,__ in sequence_changes(a,b) if tag=='equal']


def sequence_changed(a,b):
    return any(tag!='equal' for tag,*_ in sequence_changes(a,b))


def sequence_edit_span(a,b):
    return sum(max(j-i,l-k) for tag,i,j,k,l in sequence_changes(a,b) if tag!='equal')


def sequence_common_count(a,b):
    return sum(len(block) for block in sequence_equal_blocks(a,b))


def sequence_apply(a,b):
    return [value for tag,i,j,k,l in sequence_changes(a,b) for value in (a[i:j] if tag=='equal' else b[k:l] if tag!='delete' else [])]
