class Aliases:
    def __init__(self,container):self.container=container
    def bind(self,alias,target):
        if alias==target:raise ValueError("Self alias")
        self.container.bind(alias,lambda c:c.resolve(target))
    def resolve(self,key):return self.container.resolve(key)
