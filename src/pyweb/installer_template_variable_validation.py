from string import Template
def render_template(source,values,*,max_bytes=1048576):
    if not isinstance(source,str) or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid template budget")
    template=Template(source)
    if not template.is_valid():raise ValueError("Invalid template syntax")
    names=set(template.get_identifiers())
    if names!=set(values) or any(not isinstance(value,str) for value in values.values()):raise ValueError("Template variables mismatch")
    rendered=template.substitute(values)
    if len(rendered.encode("utf-8"))>max_bytes:raise ValueError("Rendered template exceeds budget")
    return rendered
