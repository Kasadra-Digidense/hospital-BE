
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)

from models.base import Base


class MedicineInvoiceItem(Base):
    __tablename__ = "medicine_invoice_items"

    # ================================================
    # PRIMARY KEY
    # ================================================

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    # ================================================
    # INVOICE AND MEDICINE REFERENCES
    # ================================================

    invoice_id = Column(
        BigInteger,
        ForeignKey(
            "medicine_invoices.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    medicine_id = Column(
        Integer,
        ForeignKey(
            "medicines.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # ================================================
    # MEDICINE SNAPSHOT DETAILS
    # ================================================

    medicine_name = Column(
        String(255),
        nullable=False,
    )

    hsn_code = Column(
        String(50),
        nullable=True,
    )

    unit = Column(
        String(50),
        nullable=True,
    )

    # ================================================
    # PRICE AND TAX RATES
    # ================================================

    sale_rate = Column(
        Numeric(14, 2),
        nullable=False,
    )

    gst_rate = Column(
        Numeric(5, 2),
        nullable=False,
        server_default="0",
    )

    cess_rate = Column(
        Numeric(5, 2),
        nullable=False,
        server_default="0",
    )

    # ================================================
    # QUANTITY AND DISCOUNT
    # ================================================

    quantity = Column(
        Numeric(12, 3),
        nullable=False,
        server_default="1",
    )

    item_discount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
    )

    # ================================================
    # TAXABLE AMOUNT AND FIXED TAX SNAPSHOTS
    # ================================================

    taxable_amount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
    )

    cgst_amount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
    )

    sgst_amount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
    )

    cess_amount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
    )

    item_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default="0",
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
            """
            sale_rate >= 0
            AND gst_rate >= 0
            AND cess_rate >= 0
            AND quantity > 0
            AND item_discount >= 0
            AND taxable_amount >= 0
            AND cgst_amount >= 0
            AND sgst_amount >= 0
            AND cess_amount >= 0
            AND item_total >= 0
            """,
            name="ck_medicine_invoice_item_values",
        ),
    )
