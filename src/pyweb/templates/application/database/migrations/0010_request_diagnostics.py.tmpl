import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_request_entries',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('request_id',sa.String(32),nullable=False,unique=True),
        sa.Column('route',sa.String(255),nullable=False),
        sa.Column('method',sa.String(8),nullable=False),
        sa.Column('status',sa.Integer(),nullable=False),
        sa.Column('duration_ms',sa.BigInteger(),nullable=False),
        sa.Column('queries',sa.Integer(),nullable=False),
        sa.Column('incomplete',sa.Boolean(),nullable=False),
        sa.Column('recorded',sa.BigInteger(),nullable=False))
    op.create_index('ix_pyweb_request_entries_recorded','pyweb_request_entries',['recorded'])


def downgrade(op):
    op.drop_index('ix_pyweb_request_entries_recorded',table_name='pyweb_request_entries')
    op.drop_table('pyweb_request_entries')
