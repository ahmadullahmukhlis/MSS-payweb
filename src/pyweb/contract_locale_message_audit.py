from string import Formatter

def placeholder_names(template):
    if not isinstance(template,str) or len(template)>16384:
        raise ValueError("Invalid template")
    names=[]
    for _,field,spec,conversion in Formatter().parse(template):
        if field is not None:
            if not field.isidentifier() or spec or conversion:
                raise ValueError("Only plain named fields are supported")
            names.append(field)
    return tuple(sorted(set(names)))

def missing_placeholders(reference,translation):
    return tuple(sorted(set(placeholder_names(reference))-set(placeholder_names(translation))))

def extra_placeholders(reference,translation):
    return missing_placeholders(translation,reference)

def compatible_placeholders(reference,translation):
    return placeholder_names(reference)==placeholder_names(translation)

def missing_message_values(template,values):
    return tuple(n for n in placeholder_names(template) if n not in values)
