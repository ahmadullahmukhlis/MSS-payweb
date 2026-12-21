from pyweb.advanced import Notifications

def test_has_channel():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.has_channel('mail')

def test_channel_count():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.channel_count()==2

def test_register_if_missing():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.register_if_missing('push',lambda r,m:True)

def test_missing_channels():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.missing_channels(['mail','push'])==('push',)

def test_has_all_channels():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.has_all_channels(['mail','sms'])

def test_send_to():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.send_to('mail','a','hello')==('a','hello')

def test_send_if():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.send_if(False,['mail'],'a','hi')=={}

def test_send_many():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.send_many(['sms'],['a','b'],'hi')==[{'sms':'sent'},{'sms':'sent'}]

def test_send_personalized():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.send_personalized(['mail'],['a'],str.upper)==[{'mail':('a','A')}]

def test_unregister_many():
    service=Notifications()
    service.register('mail',lambda recipient,message:(recipient,message))
    service.register('sms',lambda recipient,message:'sent')
    assert service.unregister_many(['mail','push'])==('mail',)
