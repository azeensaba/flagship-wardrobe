# Database design

Core tables are `users`, `clothing_items`, `media_assets`, `wear_events`, `item_preferences`, `recommendations`, `background_jobs`, and `remodel_events`. Every user-owned table carries a user foreign key where it helps authorization and query locality. Wear and remodel records are append-only behavioral events. Migrations are the only supported schema-change mechanism.

Indexes target the actual access patterns: user-scoped closet reads, wear history by item/time, period analytics by user/time, recommendation lookup by item, active category breakdowns, ready media lookup, and remodel outcome windows. Request-time analytics execute in PostgreSQL; pandas is intentionally absent from the API query layer.
