from alembic import op
import sqlalchemy as sa
revision="009";down_revision="008";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("remodel_events",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE"),nullable=False),sa.Column("recommendation_id",sa.Uuid(),sa.ForeignKey("recommendations.id",ondelete="SET NULL")),sa.Column("remodeled_at",sa.DateTime(timezone=True),nullable=False),sa.Column("notes",sa.Text()),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False));op.create_index("ix_remodel_events_user_id","remodel_events",["user_id"]);op.create_index("ix_remodel_events_item_id","remodel_events",["item_id"]);op.create_index("ix_remodel_events_recommendation_id","remodel_events",["recommendation_id"])
def downgrade():op.drop_table("remodel_events")
