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

class BackgroundJob(UUIDMixin,TimestampMixin,Base):
    __tablename__="background_jobs";__table_args__=(UniqueConstraint("user_id","idempotency_key",name="uq_background_jobs_user_key"),)
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID|None]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=True)
    kind:Mapped[str]=mapped_column(String(40),nullable=False)
    status:Mapped[str]=mapped_column(String(30),default="queued",index=True,nullable=False)
    idempotency_key:Mapped[str]=mapped_column(String(120),nullable=False)
    payload:Mapped[dict[str,object]]=mapped_column(JSONB,default=dict,nullable=False)
    result:Mapped[dict[str,object]|None]=mapped_column(JSONB,nullable=True)
    attempts:Mapped[int]=mapped_column(default=0,nullable=False)
    error:Mapped[str|None]=mapped_column(Text,nullable=True)
    started_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    finished_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)

class RemodelEvent(UUIDMixin,TimestampMixin,Base):
    __tablename__="remodel_events"
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=False)
    recommendation_id:Mapped[UUID|None]=mapped_column(ForeignKey("recommendations.id",ondelete="SET NULL"),index=True,nullable=True)
    remodeled_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False)
    notes:Mapped[str|None]=mapped_column(Text,nullable=True)
