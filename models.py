import uuid
from datetime import datetime

from sqlalchemy import UUID, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Subscriber(Base):
    __tablename__ = "subscriber"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_id: Mapped[int] = mapped_column(index=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
