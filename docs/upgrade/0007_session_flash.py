import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_session_flash',
        sa.Column('key',sa.String(64),primary_key=True),
        sa.Column('session_id',sa.String(64),sa.ForeignKey('browser_sessions.digest',ondelete='CASCADE'),nullable=False),
        sa.Column('value',sa.Text(),nullable=False))
    op.create_index('ix_pyweb_session_flash_session_id','pyweb_session_flash',['session_id'])


def downgrade(op):
    op.drop_index('ix_pyweb_session_flash_session_id',table_name='pyweb_session_flash')
    op.drop_table('pyweb_session_flash')
