from pyweb.console import Console

def test_has():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.has('app:alias')

def test_names():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.names()==('app:sample',)

def test_command():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.command('app:alias').name=='app:sample'

def test_aliases():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.aliases('app:sample')==('app:alias',)

def test_unregister():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.unregister('app:alias') and not c.has('app:sample')

def test_catalog():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.catalog()[0]['name']=='app:sample'

def test_find():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.find('sample')[0]['name']=='app:sample'

def test_namespaces():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert c.namespaces()==('app',)

def test_help_text():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert '--value' in c.help_text('app:sample')

def test_capture_many():
    from pyweb.console import Command
    class Sample(Command):
        name='app:sample'
        aliases=('app:alias',)
        description='Sample command'
        def configure(self,parser): parser.add_argument('--value',default='x')
        def handle(self,args): print(args.value)
    c=Console(); c.register(Sample())
    assert len(c.capture_many([('app:sample',['--value','a'])]))==1
