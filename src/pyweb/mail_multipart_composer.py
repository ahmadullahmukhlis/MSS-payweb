from email.message import EmailMessage

def compose_message(sender,recipient,subject,text,*,html=None):
    for value in (sender,recipient,subject):
        if not isinstance(value,str) or not value or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid mail header")
    if not isinstance(text,str) or (html is not None and not isinstance(html,str)):
        raise TypeError("Expected text bodies")
    message=EmailMessage()
    message["From"]=sender
    message["To"]=recipient
    message["Subject"]=subject
    message.set_content(text)
    if html is not None: message.add_alternative(html,subtype="html")
    return message
