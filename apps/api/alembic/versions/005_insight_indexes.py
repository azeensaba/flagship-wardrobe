from alembic import op
revision="005";down_revision="004";branch_labels=None;depends_on=None
def upgrade():
 op.create_index("ix_wear_events_user_worn_at","wear_events",["user_id","worn_at"]);op.create_index("ix_wear_events_item_worn_at","wear_events",["item_id","worn_at"]);op.create_index("ix_clothing_items_user_category","clothing_items",["user_id","category"])
def downgrade():
 op.drop_index("ix_clothing_items_user_category",table_name="clothing_items");op.drop_index("ix_wear_events_item_worn_at",table_name="wear_events");op.drop_index("ix_wear_events_user_worn_at",table_name="wear_events")
