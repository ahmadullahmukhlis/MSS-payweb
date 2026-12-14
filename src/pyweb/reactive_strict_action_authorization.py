from .reactive import Components
class StrictComponents(Components):
    def __init__(self,authorize,*,authorize_action,**kwargs):
        if not callable(authorize) or not callable(authorize_action):raise TypeError("Both policies required")
        super().__init__(lambda user,name:authorize(user,name) is True,authorize_action=lambda user,name,action:authorize_action(user,name,action) is True,**kwargs)
