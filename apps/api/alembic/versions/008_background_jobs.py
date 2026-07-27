from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="008";down_revision="007";branch_labels=None;depends_on=None
def upgrade():
    op.create_table("background_jobs",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("user_id",sa.Uuid(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("item_id",sa.Uuid(),sa.ForeignKey("clothing_items.id",ondelete="CASCADE")),sa.Column("kind",sa.String(40),nullable=False),sa.Column("status",sa.String(30),nullable=False,server_default="queued"),sa.Column("idempotency_key",sa.String(120),nullable=False),sa.Column("payload",postgresql.JSONB(),nullable=False,server_default=sa.text("'{}'::jsonb")),sa.Column("result",postgresql.JSONB()),sa.Column("attempts",sa.Integer(),nullable=False,server_default="0"),sa.Column("error",sa.Text()),sa.Column("started_at",sa.DateTime(timezone=True)),sa.Column("finished_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("user_id","idempotency_key",name="uq_background_jobs_user_key"));op.create_index("ix_background_jobs_user_id","background_jobs",["user_id"]);op.create_index("ix_background_jobs_item_id","background_jobs",["item_id"]);op.create_index("ix_background_jobs_status","background_jobs",["status"])
def downgrade():op.drop_table("background_jobs")
