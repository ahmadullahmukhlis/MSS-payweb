from sqlalchemy import inspect

class TenantAccess:
    def __init__(self,session,model,tenant,*,column="tenant_id"):
        mapper=inspect(model)
        if column not in mapper.column_attrs or tenant is None:raise ValueError("Invalid tenant boundary")
        self.session,self.model,self.tenant,self.column=session,model,tenant,column
        self.attribute=getattr(model,column)
    def query(self):
        return self.model.query(self.session).filter(self.attribute==self.tenant)
    def create(self,**values):
        if self.column in values and values[self.column]!=self.tenant:raise PermissionError("Tenant mismatch")
        return self.model.create(self.session,**{**values,self.column:self.tenant})
    def find(self,identity):
        keys=inspect(self.model).primary_key
        if len(keys)!=1:raise ValueError("Single primary key required")
        return self.query().filter(keys[0]==identity).first()
