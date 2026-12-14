"""Persist password credentials and cryptographic trusted-device recovery.
Revision ID: 0012_trusted_device_recovery
Revises: 0011_business_proactive_security
"""
from alembic import op
import sqlalchemy as sa
revision="0012_trusted_device_recovery"
down_revision="0011_business_proactive_security"
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    metadata=sa.MetaData()
    sa.Table("user_identities",metadata,sa.Column("id",sa.String(64),primary_key=True))
    sa.Table("account_credentials",metadata,
        sa.Column("owner_id",sa.String(64),sa.ForeignKey("user_identities.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("password_hash",sa.String(256),nullable=False),sa.Column("phone_number",sa.String(24),nullable=False),
        sa.Column("phone_verified",sa.Boolean(),nullable=False,server_default=sa.false()),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    sa.Table("trusted_devices",metadata,
        sa.Column("id",sa.String(64),primary_key=True),sa.Column("owner_id",sa.String(64),sa.ForeignKey("user_identities.id",ondelete="CASCADE"),nullable=False),
        sa.Column("device_id",sa.String(64),nullable=False),sa.Column("name",sa.String(100),nullable=False),
        sa.Column("public_key",sa.Text(),nullable=False),sa.Column("status",sa.String(16),nullable=False,server_default="active"),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False),sa.Column("last_used_at",sa.DateTime(timezone=True)),
        sa.Column("revoked_at",sa.DateTime(timezone=True)),sa.UniqueConstraint("owner_id","device_id",name="uq_trusted_device_owner_device"))
    sa.Table("device_pairing_challenges",metadata,
        sa.Column("id",sa.String(64),primary_key=True),sa.Column("owner_id",sa.String(64),sa.ForeignKey("user_identities.id",ondelete="CASCADE"),nullable=False),
        sa.Column("token_hash",sa.String(64),nullable=False,unique=True),sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("consumed_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    sa.Table("password_recovery_challenges",metadata,
        sa.Column("id",sa.String(64),primary_key=True),sa.Column("owner_id",sa.String(64),sa.ForeignKey("user_identities.id",ondelete="CASCADE"),nullable=False),
        sa.Column("nonce",sa.String(128),nullable=False,unique=True),sa.Column("status",sa.String(16),nullable=False,server_default="pending"),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),sa.Column("approved_device_id",sa.String(64)),
        sa.Column("consumed_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    sa.Table("password_reset_grants",metadata,
        sa.Column("id",sa.String(64),primary_key=True),sa.Column("owner_id",sa.String(64),sa.ForeignKey("user_identities.id",ondelete="CASCADE"),nullable=False),
        sa.Column("token_hash",sa.String(64),nullable=False,unique=True),sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("consumed_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    for name in ("account_credentials","trusted_devices","device_pairing_challenges","password_recovery_challenges","password_reset_grants"):
        metadata.tables[name].create(bind=bind,checkfirst=True)
    inspector = sa.inspect(bind)
    for name, columns in (("trusted_devices", ["owner_id"]), ("device_pairing_challenges", ["owner_id"]), ("password_recovery_challenges", ["owner_id"]), ("password_reset_grants", ["owner_id"])):
        index_name = "ix_" + name + "_owner_id"
        # ORM-created test/development schemas may already contain these indexes
        # even when Alembic has not recorded this revision. Keep the migration
        # safe for both fresh databases and partially initialized schemas.
        if inspector.has_table(name) and not inspector.has_index(name, index_name):
            op.create_index(index_name, name, columns)
            inspector = sa.inspect(bind)

def downgrade():
    bind=op.get_bind()
    for name in ("password_reset_grants","password_recovery_challenges","device_pairing_challenges","trusted_devices","account_credentials"):
        if sa.inspect(bind).has_table(name): op.drop_table(name)
