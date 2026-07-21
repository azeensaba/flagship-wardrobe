from alembic import op
import sqlalchemy as sa
revision="003";down_revision="002";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("media_assets",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE"),nullable=False),sa.Column("object_key",sa.String(512),nullable=False,unique=True),sa.Column("thumbnail_key",sa.String(512)),sa.Column("content_type",sa.String(100),nullable=False),sa.Column("size_bytes",sa.BigInteger(),nullable=False),sa.Column("status",sa.String(20),nullable=False,server_default="pending"),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False));op.create_index("ix_media_assets_user_id","media_assets",["user_id"]);op.create_index("ix_media_assets_item_id","media_assets",["item_id"])
def downgrade():op.drop_table("media_assets")
