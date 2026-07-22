from datetime import datetime
from uuid import UUID
from sqlalchemy import DateTime,ForeignKey,String,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from app.core.models import Base,TimestampMixin,UUIDMixin
class WearEvent(UUIDMixin,TimestampMixin,Base):
    __tablename__="wear_events";__table_args__=(UniqueConstraint("user_id","idempotency_key",name="uq_wear_events_user_id_idempotency_key"),)
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=False)
    worn_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True,nullable=False)
    idempotency_key:Mapped[str]=mapped_column(String(100),nullable=False)
    source:Mapped[str]=mapped_column(String(30),default="wore_today",nullable=False)
