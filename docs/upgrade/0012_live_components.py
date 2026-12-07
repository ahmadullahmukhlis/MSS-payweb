import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_live_instances',
        sa.Column('id',sa.String(32),primary_key=True),
        sa.Column('owner',sa.String(160),nullable=False),
        sa.Column('component',sa.String(64),nullable=False),
        sa.Column('version',sa.BigInteger(),nullable=False),
        sa.Column('expires',sa.BigInteger(),nullable=False),
        sa.Column('state',sa.Text(),nullable=False))
    op.create_index('ix_pyweb_live_instances_expires','pyweb_live_instances',['expires'])


def downgrade(op):
    op.drop_index('ix_pyweb_live_instances_expires',table_name='pyweb_live_instances')
    op.drop_table('pyweb_live_instances')
