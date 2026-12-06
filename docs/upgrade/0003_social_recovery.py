import sqlalchemy as sa

def upgrade(op):
    op.create_table('mfa_recovery_codes',sa.Column('digest',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False))
    op.create_index('ix_mfa_recovery_codes_user_id','mfa_recovery_codes',['user_id'])
    op.create_table('social_attempts',sa.Column('state_digest',sa.String(64),primary_key=True),sa.Column('browser_digest',sa.String(64),nullable=False),sa.Column('provider',sa.String(32),nullable=False),sa.Column('verifier',sa.String(128),nullable=False),sa.Column('nonce',sa.String(128),nullable=False),sa.Column('expires',sa.Integer,nullable=False))
    op.create_index('ix_social_attempts_expires','social_attempts',['expires'])
    op.create_table('social_identities',sa.Column('provider',sa.String(32),primary_key=True),sa.Column('subject',sa.String(255),primary_key=True),sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.UniqueConstraint('provider','user_id'))
    op.create_index('ix_social_identities_user_id','social_identities',['user_id'])

def downgrade(op):
    for name in ('social_identities','social_attempts','mfa_recovery_codes'): op.drop_table(name)
