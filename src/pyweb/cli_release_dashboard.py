"""Display local deployment findings without claiming production certification."""
import json
import sys
from .cli_presentation import color_enabled, paint
from .cli_tables import clean_cell

def release_summary(issues, *, strict=False):
    findings=list(issues)
    errors=sum(item["level"]=="error" for item in findings)
    warnings=sum(item["level"]=="warning" for item in findings)
    blocked=bool(errors or (strict and warnings))
    return {"status":"blocked" if blocked else "warnings" if warnings else "no_issues_detected","errors":errors,"warnings":warnings,"strict":strict,"issues":findings,"independent_review_required":True}

def show_release_report(issues, *, strict=False, as_json=False, color_mode=None, stream=None, title="MSS PayWeb · Deployment readiness"):
    stream=sys.stdout if stream is None else stream
    result=release_summary(issues,strict=strict)
    if as_json:
        print(json.dumps(result,ensure_ascii=False),file=stream)
    else:
        color=color_enabled(stream,color_mode)
        print(paint(title,"1;32",color),file=stream)
        print(file=stream)
        for item in result["issues"]:
            level=item["level"]
            label=paint(clean_cell(level.upper()),"1;31" if level=="error" else "1;33",color)
            print("  "+label+"  "+clean_cell(item["code"]),file=stream)
            print("    "+clean_cell(item["message"]),file=stream)
        if not result["issues"]:
            print("  No configuration issues detected",file=stream)
        print(file=stream)
        print(f'Errors: {result["errors"]} · Warnings: {result["warnings"]}',file=stream)
        labels={"blocked":("Deployment check blocked","31"),"warnings":("Review warnings before deployment","33"),"no_issues_detected":("Local checks completed","32")}
        label,style=labels[result["status"]]
        print(paint(label,"1;"+style,color),file=stream)
        print("Independent production security review is still required.",file=stream)
    return int(result["status"]=="blocked")
