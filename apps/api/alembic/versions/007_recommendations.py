from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="007";down_revision="006";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("recommendations",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE"),nullable=False),sa.Column("decision",sa.String(30),nullable=False),sa.Column("reason",sa.Text(),nullable=False),sa.Column("target_style",sa.String(50)),sa.Column("provider",sa.String(80)),sa.Column("model_id",sa.String(120)),sa.Column("prompt_version",sa.String(50)),sa.Column("structured_response",postgresql.JSONB()),sa.Column("status",sa.String(30),nullable=False,server_default="completed"),sa.Column("latency_ms",sa.Integer()),sa.Column("failure_information",sa.Text()),sa.Column("user_outcome",sa.String(30)),sa.Column("completed_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False));op.create_index("ix_recommendations_user_id","recommendations",["user_id"]);op.create_index("ix_recommendations_item_id","recommendations",["item_id"])
def downgrade():op.drop_table("recommendations")
