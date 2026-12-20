from collections.abc import Mapping

def resolve_layers(layers):
    values, sources = {}, {}
    seen=set()
    for index,(name, layer) in enumerate(layers):
        if index>=100:raise ValueError('Too many configuration layers')
        if not isinstance(name,str) or not name or not isinstance(layer,Mapping):
            raise ValueError("Invalid configuration layer")
        if name in seen or len(layer)>10000:raise ValueError('Invalid configuration layer inventory')
        seen.add(name)
        for key,value in layer.items():
            if not isinstance(key,str) or not key:
                raise ValueError("Invalid configuration key")
            values[key]=value
            sources[key]=name
    return values,sources


def layer_history(layers):
    from itertools import islice
    rows=tuple(islice(layers,101))
    resolve_layers(rows)
    history={}
    for name,layer in rows:
        for key in layer:history.setdefault(key,[]).append(name)
    return {key:tuple(sources) for key,sources in history.items()}
