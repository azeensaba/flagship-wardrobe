from uuid import UUID
from sqlalchemy import BigInteger,ForeignKey,String
from sqlalchemy.orm import Mapped,mapped_column
from app.core.models import Base,TimestampMixin,UUIDMixin
class MediaAsset(UUIDMixin,TimestampMixin,Base):
    __tablename__="media_assets"
    user_id:Mapped[UUID]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    item_id:Mapped[UUID]=mapped_column(ForeignKey("clothing_items.id",ondelete="CASCADE"),index=True,nullable=False)
    object_key:Mapped[str]=mapped_column(String(512),unique=True,nullable=False)
    thumbnail_key:Mapped[str|None]=mapped_column(String(512),nullable=True)
    content_type:Mapped[str]=mapped_column(String(100),nullable=False)
    size_bytes:Mapped[int]=mapped_column(BigInteger,nullable=False)
    status:Mapped[str]=mapped_column(String(20),default="pending",nullable=False)
