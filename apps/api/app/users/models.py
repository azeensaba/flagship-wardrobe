from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column
from app.core.models import Base,TimestampMixin,UUIDMixin
class User(UUIDMixin,TimestampMixin,Base):
    __tablename__="users"
    oidc_subject:Mapped[str]=mapped_column(String(255),unique=True,index=True,nullable=False)
    email:Mapped[str|None]=mapped_column(String(320),nullable=True)
