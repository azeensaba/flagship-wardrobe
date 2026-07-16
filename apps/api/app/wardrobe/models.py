from datetime import date
from decimal import Decimal
from uuid import UUID
from sqlalchemy import Boolean,Date,ForeignKey,Numeric,String,Text
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.core.models import Base,TimestampMixin,UUIDMixin
class ClothingItem(UUIDMixin,TimestampMixin,Base):
    __tablename__="clothing_items"
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    name:Mapped[str]=mapped_column(String(120),nullable=False)
    category:Mapped[str]=mapped_column(String(50),index=True,nullable=False)
    color:Mapped[str]=mapped_column(String(50),nullable=False)
    purchase_price:Mapped[Decimal|None]=mapped_column(Numeric(10,2),nullable=True)
    purchase_date:Mapped[date|None]=mapped_column(Date,nullable=True)
    seasonality:Mapped[str]=mapped_column(String(30),default="all_season",nullable=False)
    notes:Mapped[str|None]=mapped_column(Text,nullable=True)
    is_archived:Mapped[bool]=mapped_column(Boolean,default=False,nullable=False)
