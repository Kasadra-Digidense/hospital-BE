
from sqlalchemy import Column, Integer, String, Numeric, Text, Boolean, DateTime, func
from models.base import Base


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    name = Column(String(255), nullable=False)
    hsn_code = Column(String(50), nullable=True)
    unit = Column(String(50), nullable=True)

    sale_rate = Column(Numeric(12, 2), nullable=False)
    gst_rate = Column(Numeric(5, 2), nullable=False, default=0)
    cess_rate = Column(Numeric(5, 2), nullable=False, default=0)

    description = Column(Text, nullable=True)

    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
