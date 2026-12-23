"""Evaluate composite route requirements from one feature snapshot."""
from fastapi import Depends,HTTPException
from .pennant import Features
from .pennant_guard import FeatureContext
from .persistent_feature_assignments import Assignments

def require_features(features,names,resolve_context,*,mode="all"):
    if not isinstance(features,Features) or not callable(resolve_context):
        raise TypeError("Feature catalog and trusted resolver required")
    if mode not in ("all","any") or not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Invalid feature requirement")
    if any(not isinstance(n,str) or n not in features.definitions for n in names) or len(set(names))!=len(names):
        raise ValueError("Unknown or duplicate feature")
    names=tuple(names)
    def guard(context=Depends(resolve_context)):
        if not isinstance(context,FeatureContext) or context.principal is None:
            raise HTTPException(404,"Not found")
        try:Assignments.validate(names[0],context.subject)
        except ValueError:raise HTTPException(404,"Not found") from None
        result=features.snapshot(context.subject,context.principal,names=names)
        if not (all(result.values()) if mode=="all" else any(result.values())):
            raise HTTPException(404,"Not found")
        return context
    return guard

def feature_expression(expression,catalog,*,max_nodes=100):
    if type(max_nodes) is not int or not 1<=max_nodes<=500: raise ValueError("Invalid expression budget")
    names=set(catalog);count=0
    def visit(node,depth=0):
        nonlocal count
        count+=1
        if count>max_nodes or depth>12: raise ValueError("Expression exceeds budget")
        if isinstance(node,str):
            if node not in names: raise ValueError("Unknown feature")
            return node
        if not isinstance(node,dict) or len(node)!=1: raise ValueError("Invalid expression")
        op,children=next(iter(node.items()))
        if op=="not": return {"not":visit(children,depth+1)}
        if op not in ("all","any") or not isinstance(children,(tuple,list)) or not 1<=len(children)<=100: raise ValueError("Invalid expression")
        return {op:tuple(visit(child,depth+1) for child in children)}
    return visit(expression)

def expression_names(expression,catalog):
    node=feature_expression(expression,catalog);result=[]
    def walk(v):
        if isinstance(v,str): result.append(v);return
        op,children=next(iter(v.items()))
        if op=="not": walk(children)
        else:
            for child in children: walk(child)
    walk(node)
    return tuple(dict.fromkeys(result))

def evaluate_expression(expression,snapshot):
    if not isinstance(snapshot,dict) or any(type(v) is not bool for v in snapshot.values()): raise ValueError("Invalid feature snapshot")
    node=feature_expression(expression,snapshot)
    def visit(v):
        if isinstance(v,str): return snapshot[v]
        op,children=next(iter(v.items()))
        if op=="not": return not visit(children)
        return (all if op=="all" else any)(visit(child) for child in children)
    return visit(node)

def feature_expression_decision(features,expression,context):
    if not isinstance(context,FeatureContext) or context.principal is None: raise HTTPException(404,"Not found")
    names=expression_names(expression,features.definitions)
    for name in names: Assignments.validate(name,context.subject)
    return evaluate_expression(expression,features.snapshot(context.subject,context.principal,names=names))

def require_feature_expression(features,expression,resolve_context):
    if not isinstance(features,Features) or not callable(resolve_context): raise TypeError("Feature catalog required")
    node=feature_expression(expression,features.definitions)
    def guard(context=Depends(resolve_context)):
        try: allowed=feature_expression_decision(features,node,context)
        except ValueError: raise HTTPException(404,"Not found") from None
        if not allowed: raise HTTPException(404,"Not found")
        return context
    return guard

def feature_all_expression(*names):
    if not names or any(not isinstance(v,str) or not v for v in names): raise ValueError("Invalid names")
    return feature_expression({"all":names},names)

def feature_any_expression(*names):
    if not names or any(not isinstance(v,str) or not v for v in names): raise ValueError("Invalid names")
    return feature_expression({"any":names},names)

def feature_exclusion_expression(required,excluded):
    if not isinstance(required,(list,tuple)) or not isinstance(excluded,(list,tuple)) or not required or not excluded or set(required)&set(excluded): raise ValueError("Invalid selection")
    return feature_expression({"all":[*required,*( {"not":v} for v in excluded)]},[*required,*excluded])

def expression_decision_report(expression,snapshot):
    names=expression_names(expression,snapshot)
    return {"allowed":evaluate_expression(expression,snapshot),"evaluated":{k:snapshot[k] for k in names}}

def expression_regression(expression,before,after):
    a,b=map(lambda v:evaluate_expression(expression,v),(before,after))
    return {"before":a,"after":b,"regression":a and not b}
