from datetime import datetime
from uuid import UUID
from sqlalchemy import Boolean,DateTime,ForeignKey,String,Text,UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped,mapped_column
from app.core.models import Base,TimestampMixin,UUIDMixin
class ItemPreference(UUIDMixin,TimestampMixin,Base):
    __tablename__="item_preferences";__table_args__=(UniqueConstraint("user_id","item_id",name="uq_item_preferences_user_item"),)
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=False)
    sentimental:Mapped[bool]=mapped_column(Boolean,default=False,nullable=False)
    seasonal_exempt:Mapped[bool]=mapped_column(Boolean,default=False,nullable=False)
    notes:Mapped[str|None]=mapped_column(Text,nullable=True)

class Recommendation(UUIDMixin,TimestampMixin,Base):
    __tablename__="recommendations"
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=False)
    decision:Mapped[str]=mapped_column(String(30),nullable=False)
    reason:Mapped[str]=mapped_column(Text,nullable=False)
    target_style:Mapped[str|None]=mapped_column(String(50),nullable=True)
    provider:Mapped[str|None]=mapped_column(String(80),nullable=True)
    model_id:Mapped[str|None]=mapped_column(String(120),nullable=True)
    prompt_version:Mapped[str|None]=mapped_column(String(50),nullable=True)
    structured_response:Mapped[dict[str,object]|None]=mapped_column(JSONB,nullable=True)
    status:Mapped[str]=mapped_column(String(30),default="completed",nullable=False)
    latency_ms:Mapped[int|None]=mapped_column(nullable=True)
    failure_information:Mapped[str|None]=mapped_column(Text,nullable=True)
    user_outcome:Mapped[str|None]=mapped_column(String(30),nullable=True)
    completed_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
