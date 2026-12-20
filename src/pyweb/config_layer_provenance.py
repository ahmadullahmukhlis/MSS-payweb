from collections.abc import Mapping

def resolve_layers(layers):
    values, sources = {}, {}
    for name, layer in layers:
        if not isinstance(name,str) or not name or not isinstance(layer,Mapping):
            raise ValueError("Invalid configuration layer")
        for key,value in layer.items():
            if not isinstance(key,str) or not key:
                raise ValueError("Invalid configuration key")
            values[key]=value
            sources[key]=name
    return values,sources
