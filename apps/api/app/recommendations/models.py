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
