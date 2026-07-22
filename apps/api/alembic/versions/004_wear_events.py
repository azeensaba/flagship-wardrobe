from alembic import op
import sqlalchemy as sa
revision="004";down_revision="003";branch_labels=None;depends_on=None
def upgrade():
 op.create_table("wear_events",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE"),nullable=False),sa.Column("worn_at",sa.DateTime(timezone=True),nullable=False),sa.Column("idempotency_key",sa.String(100),nullable=False),sa.Column("source",sa.String(30),nullable=False,server_default="wore_today"),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("user_id","idempotency_key",name="uq_wear_events_user_id_idempotency_key"));op.create_index("ix_wear_events_user_id","wear_events",["user_id"]);op.create_index("ix_wear_events_item_id","wear_events",["item_id"]);op.create_index("ix_wear_events_worn_at","wear_events",["worn_at"])
def downgrade():op.drop_table("wear_events")
