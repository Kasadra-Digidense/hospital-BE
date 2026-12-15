
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Integer,
    func,
)

from models.base import Base


class MedicineInvoiceNumberCounter(Base):
    __tablename__ = "medicine_invoice_number_counters"

    # ================================================
    # BUSINESS YEAR - PRIMARY KEY
    # ================================================

    business_year = Column(
        Integer,
        primary_key=True,
    )

    # ================================================
    # LAST GENERATED BILL NUMBER
    # ================================================

    last_number = Column(
        BigInteger,
        nullable=False,
        server_default="0",
    )

    # ================================================
    # UPDATED DATE
    # ================================================

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ================================================
    # DATABASE VALIDATION
    # ================================================

    __table_args__ = (
        CheckConstraint(
            "business_year >= 2000",
            name="ck_medicine_invoice_counter_year",
        ),

        CheckConstraint(
            "last_number >= 0",
            name="ck_medicine_invoice_counter_number",
        ),
    )
