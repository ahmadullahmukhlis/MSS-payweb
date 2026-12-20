from pyweb.mail_composition import Mail

def deliver(message,transport,*,maximum_recipients=100,maximum_bytes=26214400):
    """Validate aggregate envelope limits before invoking the supplied SMTP transport."""
    if not isinstance(message,Mail) or not callable(getattr(transport,"send_message",None)):
        raise TypeError("Mail and SMTP transport required")
    if type(maximum_recipients) is not int or not 1<=maximum_recipients<=300 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=104857600:
        raise ValueError("Invalid delivery limits")
    recipients=message.recipients()
    if not 1<=len(recipients)<=maximum_recipients:raise ValueError("Recipient budget exceeded")
    message.message_id()
    if len(message.as_bytes())>maximum_bytes:raise ValueError("Message byte budget exceeded")
    return message.send(transport)
