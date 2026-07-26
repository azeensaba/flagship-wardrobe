from alembic import op
import sqlalchemy as sa
revision="006";down_revision="005";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("item_preferences",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE"),nullable=False),sa.Column("sentimental",sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column("seasonal_exempt",sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column("notes",sa.Text()),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("user_id","item_id",name="uq_item_preferences_user_item"));op.create_index("ix_item_preferences_user_id","item_preferences",["user_id"]);op.create_index("ix_item_preferences_item_id","item_preferences",["item_id"])
def downgrade():op.drop_table("item_preferences")
