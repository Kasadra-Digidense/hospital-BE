
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)

from models.base import Base


class MedicineInvoicePayment(Base):
    __tablename__ = "medicine_invoice_payments"

    # ================================================
    # PRIMARY KEY
    # ================================================

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    # ================================================
    # INVOICE REFERENCE
    # ================================================

    invoice_id = Column(
        BigInteger,
        ForeignKey(
            "medicine_invoices.id",
            name="fk_medicine_invoice_payment_invoice",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # ================================================
    # PAYMENT DETAILS
    # ================================================

    amount = Column(
        Numeric(14, 2),
        nullable=False,
    )

    payment_method = Column(
        String(30),
        nullable=False,
    )

    payment_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    reference_number = Column(
        String(100),
        nullable=True,
    )

    notes = Column(
        Text,
        nullable=True,
    )

    # ================================================
    # CREATED DATE
    # ================================================

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # ================================================
    # DATABASE VALIDATION
    # ================================================

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_medicine_invoice_payment_amount",
        ),

        CheckConstraint(
            "payment_method IN ('Cash', 'UPI', 'Card')",
            name="ck_medicine_invoice_payment_method",
        ),
    )
