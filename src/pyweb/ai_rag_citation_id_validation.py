import json
def validate_cited_answer(raw,sources,*,max_bytes=65536):
    if not isinstance(raw,str) or len(raw.encode())>max_bytes:raise ValueError("Invalid answer")
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError("Duplicate answer field")
            result[key]=value
        return result
    result=json.loads(raw,object_pairs_hook=pairs)
    if not isinstance(result,dict) or set(result)!={"answer","citations"} or not isinstance(result["answer"],str) or not isinstance(result["citations"],list):raise ValueError("Invalid answer structure")
    available={source["id"] for source in sources}
    if any(not isinstance(i,str) or i not in available for i in result["citations"]):raise ValueError("Unknown citation")
    if len(set(result["citations"]))!=len(result["citations"]):raise ValueError("Duplicate citation")
    return result

def source_index(sources,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000 or not isinstance(sources,(tuple,list)) or len(sources)>limit:raise ValueError("Invalid source selection")
    result={}
    for source in sources:
        if not isinstance(source,dict) or not isinstance(source.get("id"),str) or not 1<=len(source["id"])<=180 or source["id"] in result:raise ValueError("Invalid or duplicate source")
        result[source["id"]]=source
    return result

def validate_answer(raw,sources,*,max_bytes=65536,source_limit=100):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid answer budget")
    indexed=source_index(sources,limit=source_limit)
    return validate_cited_answer(raw,list(indexed.values()),max_bytes=max_bytes)

def citation_ids(answer,sources):
    index=source_index(sources)
    ids=answer["citations"]
    if not isinstance(ids,list) or any(not isinstance(i,str) or i not in index for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid citations")
    return tuple(ids)

def cited_sources(answer,sources):
    index=source_index(sources)
    return tuple(dict(index[i]) for i in citation_ids(answer,sources))

def uncited_ids(answer,sources):
    index=source_index(sources)
    cited=set(citation_ids(answer,sources))
    return tuple(i for i in index if i not in cited)

def citation_coverage(answer,sources):
    total=len(source_index(sources))
    return len(citation_ids(answer,sources))/total if total else None

def require_citations(answer,sources,*,minimum=1):
    if type(minimum) is not int or minimum<0 or len(citation_ids(answer,sources))<minimum:raise ValueError("Insufficient citations")
    return answer

def require_answer_text(answer,*,max_bytes=65536):
    value=answer.get("answer")
    if type(max_bytes) is not int or max_bytes<1 or not isinstance(value,str) or not value.strip() or len(value.encode("utf-8"))>max_bytes:raise ValueError("Invalid answer text")
    return value

def citation_summary(answer,sources):
    return {"cited":citation_ids(answer,sources),"uncited":uncited_ids(answer,sources),"coverage":citation_coverage(answer,sources)}

def cited_answer_report(raw,sources,*,max_bytes=65536):
    answer=validate_answer(raw,sources,max_bytes=max_bytes)
    return {"answer":answer,"citations":citation_summary(answer,sources)}

