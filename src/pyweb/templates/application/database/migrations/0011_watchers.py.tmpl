import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_watcher_entries',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('correlation',sa.String(32),nullable=False),
        sa.Column('kind',sa.String(16),nullable=False),
        sa.Column('action',sa.String(16),nullable=False),
        sa.Column('outcome',sa.String(8),nullable=False),
        sa.Column('duration_ms',sa.BigInteger(),nullable=False),
        sa.Column('slow',sa.Boolean(),nullable=False),
        sa.Column('status',sa.Integer(),nullable=True),
        sa.Column('count',sa.Integer(),nullable=False),
        sa.Column('recorded',sa.BigInteger(),nullable=False))
    op.create_index('ix_pyweb_watcher_entries_correlation','pyweb_watcher_entries',['correlation'])
    op.create_index('ix_pyweb_watcher_entries_recorded','pyweb_watcher_entries',['recorded'])


def downgrade(op):
    op.drop_index('ix_pyweb_watcher_entries_recorded',table_name='pyweb_watcher_entries')
    op.drop_index('ix_pyweb_watcher_entries_correlation',table_name='pyweb_watcher_entries')
    op.drop_table('pyweb_watcher_entries')
