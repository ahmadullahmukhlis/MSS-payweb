import sqlalchemy as sa
from sqlalchemy.dialects.mysql import MEDIUMBLOB


def upgrade(op):
    op.create_table('pyweb_live_uploads',
        sa.Column('id',sa.String(32),primary_key=True),
        sa.Column('instance',sa.String(32),nullable=False),
        sa.Column('owner',sa.String(160),nullable=False),
        sa.Column('expires',sa.BigInteger(),nullable=False),
        sa.Column('claimed',sa.String(32),nullable=False),
        sa.Column('content',sa.LargeBinary().with_variant(MEDIUMBLOB(),'mysql').with_variant(MEDIUMBLOB(),'mariadb'),nullable=False))
    op.create_index('ix_pyweb_live_uploads_instance','pyweb_live_uploads',['instance'])
    op.create_index('ix_pyweb_live_uploads_expires','pyweb_live_uploads',['expires'])


def downgrade(op):
    op.drop_index('ix_pyweb_live_uploads_expires',table_name='pyweb_live_uploads')
    op.drop_index('ix_pyweb_live_uploads_instance',table_name='pyweb_live_uploads')
    op.drop_table('pyweb_live_uploads')
