import sqlalchemy as sa

def upgrade(op):
    op.create_table('pyweb_oauth_grants',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('kind',sa.String(12),nullable=False),sa.Column('client_id',sa.String(128),nullable=False),sa.Column('session_id',sa.String(64),sa.ForeignKey('browser_sessions.digest',ondelete='CASCADE'),nullable=False),sa.Column('redirect_uri',sa.String(1024),nullable=False),sa.Column('challenge',sa.String(43),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_oauth_grants_session_id','pyweb_oauth_grants',['session_id'])
    op.create_index('ix_pyweb_oauth_grants_expires','pyweb_oauth_grants',['expires'])
    op.create_table('pyweb_rate_windows',sa.Column('key',sa.String(64),primary_key=True),sa.Column('hits',sa.Integer,nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_rate_windows_expires','pyweb_rate_windows',['expires'])

def downgrade(op):
    op.drop_table('pyweb_rate_windows')
    op.drop_table('pyweb_oauth_grants')
