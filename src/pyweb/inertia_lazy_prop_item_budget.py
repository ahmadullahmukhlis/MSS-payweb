from .inertia import lazy
def bounded_prop(loader,*,max_items=1000):
    if not callable(loader) or type(max_items) is not int or not 1<=max_items<=100000:raise ValueError("Invalid prop loader")
    def load():
        rows=[]
        for item in loader():
            if len(rows)>=max_items:raise ValueError("Prop item budget exceeded")
            rows.append(item)
        return rows
    return lazy(load)
