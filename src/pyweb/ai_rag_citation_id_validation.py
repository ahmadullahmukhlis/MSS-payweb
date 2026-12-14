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
