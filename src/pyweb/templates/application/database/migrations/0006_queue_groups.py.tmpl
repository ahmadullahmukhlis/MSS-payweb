import sqlalchemy as sa


def upgrade(op):
    op.add_column('jobs',sa.Column('group_id',sa.String(32),nullable=True))
    op.add_column('jobs',sa.Column('chain_step',sa.Integer,nullable=True))
    op.create_index('ix_jobs_group_id','jobs',['group_id'])


def downgrade(op):
    # A waiting job cannot be safely run by an older worker.
    conn=op.get_bind()
    if conn.execute(sa.text("SELECT COUNT(*) FROM jobs WHERE state='waiting'")).scalar_one():
        raise RuntimeError('Finish or remove waiting chain jobs before downgrading')
    op.drop_index('ix_jobs_group_id',table_name='jobs')
    with op.batch_alter_table('jobs') as batch:
        batch.drop_column('chain_step')
        batch.drop_column('group_id')
