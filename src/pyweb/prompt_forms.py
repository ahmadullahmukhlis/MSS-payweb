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

def validate_questions(questions):
    from itertools import islice
    rows=tuple(islice(questions,51))
    if not 1<=len(rows)<=50 or any(not isinstance(q,Question) for q in rows) or len({q.name for q in rows})!=len(rows):raise ValueError('Invalid form')
    return rows

def question_names(questions):
    return tuple(q.name for q in validate_questions(questions))

def question_catalog(questions):
    return {q.name:{'label':q.label,'kind':q.kind,'options':dict(q.options)} for q in validate_questions(questions)}

def select_questions(questions,names):
    rows=validate_questions(questions)
    if not isinstance(names,(list,tuple)) or not names or len(set(names))!=len(names) or not set(names)<={q.name for q in rows}:raise ValueError('Invalid question selection')
    return tuple(q for q in rows if q.name in names)

def merge_questions(*forms):
    return validate_questions(q for form in forms for q in validate_questions(form))

def answer_type_valid(question,value):
    if question.kind=='text':return isinstance(value,str)
    if question.kind=='confirm':return type(value) is bool
    if question.kind=='select':return isinstance(value,str) and value in question.options
    return isinstance(value,(list,tuple)) and all(isinstance(v,str) and v in question.options for v in value) and len(set(value))==len(value)

def validate_answers(questions,answers):
    from .orm_tools import sync_call
    rows=validate_questions(questions)
    if not isinstance(answers,dict) or set(answers)-{q.name for q in rows}:raise ValueError('Unknown answer')
    result={}
    for q in rows:
        if sync_call(q.when,MappingProxyType(dict(result))) is not True:
            if q.name in answers:raise ValueError('Unexpected inactive answer')
            continue
        if q.name not in answers:raise ValueError('Missing answer')
        value=answers[q.name]
        if not answer_type_valid(q,value) or sync_call(q.validate,value) is not True:raise ValueError('Invalid answer')
        result[q.name]=value
    return result

def answer_document(questions,answers):
    from copy import deepcopy
    return deepcopy(validate_answers(questions,answers))

def answer_diff(questions,before,after):
    a,b=answer_document(questions,before),answer_document(questions,after)
    return {k:{'before':a.get(k),'after':b.get(k)} for k in dict.fromkeys((*a,*b)) if k not in a or k not in b or a[k]!=b[k]}

def collect_validated(prompts,questions,*,confirm_label='Apply these settings?'):
    rows=validate_questions(questions)
    answers=collect(prompts,rows,confirm_label=confirm_label)
    return None if answers is None else validate_answers(rows,answers)
