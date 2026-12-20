"""Public Inertia API for the matching PyWeb framework."""
from pyweb.inertia import Inertia,Prop,lazy,optional,always,deferred,merge,deep_merge
from pyweb.inertia_starter import install,mount_inertia
from .pages import PageRouter
__all__=["Inertia","Prop","lazy","optional","always","deferred","merge","deep_merge","install","mount_inertia","PageRouter"]
