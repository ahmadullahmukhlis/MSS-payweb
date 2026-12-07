import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_queue_attempts',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('worker',sa.String(32),nullable=False),
        sa.Column('outcome',sa.String(16),nullable=False),
        sa.Column('minute',sa.Integer(),nullable=False),
        sa.Column('runtime_ms',sa.BigInteger(),nullable=False))
    op.create_index('ix_pyweb_queue_attempts_minute','pyweb_queue_attempts',['minute'])


def downgrade(op):
    op.drop_index('ix_pyweb_queue_attempts_minute',table_name='pyweb_queue_attempts')
    op.drop_table('pyweb_queue_attempts')
