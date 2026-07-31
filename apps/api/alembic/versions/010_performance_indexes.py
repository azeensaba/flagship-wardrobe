from alembic import op
import sqlalchemy as sa
revision="010";down_revision="009";branch_labels=None;depends_on=None
def upgrade():
    op.create_index("ix_clothing_items_active_user_category","clothing_items",["user_id","category"],postgresql_where=sa.text("is_archived = false"))
    op.create_index("ix_media_assets_item_status_created","media_assets",["item_id","status","created_at"])
    op.create_index("ix_remodel_events_user_remodeled_at","remodel_events",["user_id","remodeled_at"])
def downgrade():
    op.drop_index("ix_remodel_events_user_remodeled_at",table_name="remodel_events")
    op.drop_index("ix_media_assets_item_status_created",table_name="media_assets")
    op.drop_index("ix_clothing_items_active_user_category",table_name="clothing_items")
