from alembic import op
import sqlalchemy as sa
revision="002";down_revision="001";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("clothing_items",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("name",sa.String(120),nullable=False),sa.Column("category",sa.String(50),nullable=False),sa.Column("color",sa.String(50),nullable=False),sa.Column("purchase_price",sa.Numeric(10,2)),sa.Column("purchase_date",sa.Date()),sa.Column("seasonality",sa.String(30),nullable=False,server_default="all_season"),sa.Column("notes",sa.Text()),sa.Column("is_archived",sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False));op.create_index("ix_clothing_items_user_id","clothing_items",["user_id"]);op.create_index("ix_clothing_items_category","clothing_items",["category"])
def downgrade():op.drop_table("clothing_items")
