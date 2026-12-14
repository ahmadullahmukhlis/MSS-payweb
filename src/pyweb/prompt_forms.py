"""Typed conditional interactive forms for application-owned CLI workflows."""
from dataclasses import dataclass,field
from types import MappingProxyType
import re
from .prompts import Prompts,_label
@dataclass(frozen=True)
class Question:
    name:str
    label:str
    kind:str="text"
    options:dict=field(default_factory=dict)
    when:object=lambda answers:True
    validate:object=lambda value:True
    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}",self.name):raise ValueError("Invalid question name")
        _label(self.label)
        if self.kind not in ("text","confirm","select","multiselect") or not callable(self.when) or not callable(self.validate):raise ValueError("Invalid question")
        if self.kind in ("select","multiselect") and not self.options:raise ValueError("Choices required")
def collect(prompts,questions,*,confirm_label="Apply these settings?"):
    if not isinstance(prompts,Prompts):raise TypeError("Prompts required")
    questions=tuple(questions)
    if not 1<=len(questions)<=50 or any(not isinstance(q,Question) for q in questions) or len({q.name for q in questions})!=len(questions):raise ValueError("Invalid form")
    _label(confirm_label)
    answers={}
    for q in questions:
        if q.when(MappingProxyType(dict(answers))) is not True:continue
        if q.kind=="text":value=prompts.text(q.label,validate=q.validate)
        elif q.kind=="confirm":value=prompts.confirm(q.label)
        elif q.kind=="select":value=prompts.select(q.label,q.options)
        else:value=prompts.multiselect(q.label,q.options)
        if q.validate(value) is not True:raise ValueError("Form validation failed")
        answers[q.name]=value
    return answers if prompts.confirm(confirm_label,default=False) else None
