import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_queue_workers',
        sa.Column('id',sa.String(32),primary_key=True),
        sa.Column('state',sa.String(16),nullable=False),
        sa.Column('paused',sa.Boolean(),nullable=False),
        sa.Column('started',sa.BigInteger(),nullable=False),
        sa.Column('seen',sa.BigInteger(),nullable=False),
        sa.Column('expires',sa.BigInteger(),nullable=False))
    op.create_index('ix_pyweb_queue_workers_expires','pyweb_queue_workers',['expires'])


def downgrade(op):
    op.drop_index('ix_pyweb_queue_workers_expires',table_name='pyweb_queue_workers')
    op.drop_table('pyweb_queue_workers')
