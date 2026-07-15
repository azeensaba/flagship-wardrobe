from alembic import op
import sqlalchemy as sa
revision="001";down_revision=None;branch_labels=None;depends_on=None
def upgrade():
    op.create_table("users",sa.Column("id",sa.Uuid(),primary_key=True),sa.Column("oidc_subject",sa.String(255),nullable=False),sa.Column("email",sa.String(320)),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("oidc_subject",name="uq_users_oidc_subject"));op.create_index("ix_users_oidc_subject","users",["oidc_subject"])
def downgrade():op.drop_table("users")
