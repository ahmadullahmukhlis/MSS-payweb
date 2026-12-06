import sqlalchemy as sa
from sqlalchemy.dialects.mysql import VARCHAR

def upgrade(op):
    op.create_table('pyweb_cache',sa.Column('key',sa.String(255),primary_key=True),sa.Column('value',sa.Text,nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_cache_expires','pyweb_cache',['expires'])
    op.create_table('pyweb_leases',sa.Column('key',sa.String(255),primary_key=True),sa.Column('owner',sa.String(64),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_leases_expires','pyweb_leases',['expires'])
    op.create_table('pyweb_broadcasts',sa.Column('id',sa.Integer,primary_key=True),sa.Column('channel',sa.String(160),nullable=False),sa.Column('payload',sa.Text,nullable=False),sa.Column('created',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_broadcasts_channel','pyweb_broadcasts',['channel']);op.create_index('ix_pyweb_broadcasts_created','pyweb_broadcasts',['created'])
    op.create_table('pyweb_vectors',sa.Column('collection',sa.String(120),primary_key=True),sa.Column('key',sa.String(180),primary_key=True),sa.Column('vector',sa.Text,nullable=False),sa.Column('text',sa.Text,nullable=False))
    op.create_table('pyweb_billing_events',sa.Column('id',sa.String(255),primary_key=True),sa.Column('kind',sa.String(120),nullable=False),sa.Column('created',sa.Integer,nullable=False))
    op.create_table('pyweb_subscriptions',sa.Column('id',sa.String(255),primary_key=True),sa.Column('customer',sa.String(255),nullable=False),sa.Column('status',sa.String(40),nullable=False),sa.Column('event_time',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_subscriptions_customer','pyweb_subscriptions',['customer'])
    op.create_table('pyweb_passkeys',sa.Column('id',sa.String(1024).with_variant(VARCHAR(1024,charset='ascii',collation='ascii_bin'),'mysql'),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('public_key',sa.LargeBinary,nullable=False),sa.Column('sign_count',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_passkeys_user_id','pyweb_passkeys',['user_id'])
    op.create_table('pyweb_passkey_ceremonies',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('purpose',sa.String(20),nullable=False),sa.Column('challenge',sa.LargeBinary,nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_pyweb_passkey_ceremonies_expires','pyweb_passkey_ceremonies',['expires'])

def downgrade(op):
    for name in ('pyweb_passkey_ceremonies','pyweb_passkeys','pyweb_subscriptions','pyweb_billing_events','pyweb_vectors','pyweb_broadcasts','pyweb_leases','pyweb_cache'):op.drop_table(name)
