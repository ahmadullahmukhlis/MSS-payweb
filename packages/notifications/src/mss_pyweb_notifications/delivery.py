from pyweb.notification_delivery_fanout import fanout
from pyweb.notification_template_catalog import NotificationCatalog

def deliver_template(catalog,channels,recipient,*,name,locale,context,selected,max_output=10000):
    """Preflight explicit channel selection and render one trusted template."""
    if not isinstance(catalog,NotificationCatalog):raise TypeError("NotificationCatalog required")
    if not isinstance(channels,dict) or len(channels)>32 or not isinstance(selected,(list,tuple)) or not 1<=len(selected)<=32:
        raise ValueError("Invalid delivery selection")
    if any(not isinstance(n,str) or n not in channels or not callable(channels[n]) for n in selected) or len(set(selected))!=len(selected):
        raise ValueError("Invalid delivery selection")
    if any(not isinstance(n,str) or not 1<=len(n)<=80 for n in channels):
        raise ValueError("Invalid channel registry")
    message=catalog.render(name,locale,context,max_output=max_output)
    return fanout(channels,recipient,message,selected=selected)
