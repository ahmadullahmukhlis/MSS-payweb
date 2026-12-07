import sqlalchemy as sa


def upgrade(op):
    op.create_table('pyweb_financial_records',
        sa.Column('id',sa.String(255),primary_key=True),
        sa.Column('kind',sa.String(16),nullable=False),
        sa.Column('customer',sa.String(255),nullable=True),
        sa.Column('payment',sa.String(255),nullable=True),
        sa.Column('currency',sa.String(3),nullable=False),
        sa.Column('status',sa.String(40),nullable=False),
        sa.Column('amount',sa.BigInteger(),nullable=False),
        sa.Column('received',sa.BigInteger(),nullable=False),
        sa.Column('event_time',sa.BigInteger(),nullable=False),
        sa.Column('needs_review',sa.Boolean(),nullable=False))
    op.create_index('ix_pyweb_financial_records_customer','pyweb_financial_records',['customer'])
    op.create_index('ix_pyweb_financial_records_payment','pyweb_financial_records',['payment'])
    op.create_table('pyweb_billing_movements',
        sa.Column('event_id',sa.String(255),sa.ForeignKey('pyweb_billing_events.id'),primary_key=True),
        sa.Column('record_id',sa.String(255),sa.ForeignKey('pyweb_financial_records.id'),nullable=False),
        sa.Column('currency',sa.String(3),nullable=False),
        sa.Column('amount',sa.BigInteger(),nullable=False),
        sa.Column('debit',sa.String(32),nullable=False),
        sa.Column('credit',sa.String(32),nullable=False))
    op.create_index('ix_pyweb_billing_movements_record_id','pyweb_billing_movements',['record_id'])


def downgrade(op):
    op.drop_index('ix_pyweb_billing_movements_record_id',table_name='pyweb_billing_movements')
    op.drop_table('pyweb_billing_movements')
    op.drop_index('ix_pyweb_financial_records_payment',table_name='pyweb_financial_records')
    op.drop_index('ix_pyweb_financial_records_customer',table_name='pyweb_financial_records')
    op.drop_table('pyweb_financial_records')
