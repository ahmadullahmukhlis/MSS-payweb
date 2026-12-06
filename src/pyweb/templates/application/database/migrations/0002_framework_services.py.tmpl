import sqlalchemy as sa

def upgrade(op):
    op.add_column('jobs',sa.Column('lease_until',sa.Integer,nullable=True))
    op.add_column('jobs',sa.Column('lease_token',sa.String(64),nullable=True))
    op.execute(sa.text("UPDATE jobs SET state='pending' WHERE state='running'"))
    op.create_table('browser_sessions',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('csrf',sa.String(64),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_browser_sessions_user_id','browser_sessions',['user_id'])
    op.create_index('ix_browser_sessions_expires','browser_sessions',['expires'])
    op.create_table('account_states',sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('verified',sa.Integer,nullable=False),sa.Column('mfa_secret',sa.String(512)),sa.Column('last_step',sa.Integer,nullable=False))
    op.create_table('account_actions',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('purpose',sa.String(30),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_account_actions_user_id','account_actions',['user_id'])
    op.create_table('feature_flags',sa.Column('name',sa.String(150),primary_key=True),sa.Column('enabled',sa.Integer,nullable=False))

def downgrade(op):
    for name in ('feature_flags','account_actions','account_states','browser_sessions'): op.drop_table(name)
    op.drop_column('jobs','lease_token'); op.drop_column('jobs','lease_until')
