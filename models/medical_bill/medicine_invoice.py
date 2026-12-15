
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
    func,
)

from models.base import Base


class MedicineInvoice(Base):
    __tablename__ = "medicine_invoices"

    # =====================================================
    # PRIMARY KEY
    # =====================================================

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    # =====================================================
    # INVOICE INFORMATION
    # =====================================================

    bill_no = Column(
        String(50),
        nullable=False,
        unique=True,
    )

    # Existing patient table reference
    patient_id = Column(
        ForeignKey("patients.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Existing doctor table reference (Optional)
    doctor_id = Column(
        ForeignKey("doctors.id", ondelete="RESTRICT"),
        nullable=True,
    )

    invoice_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # =====================================================
    # BILL AMOUNT DETAILS
    # =====================================================

    subtotal = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    item_discount_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    taxable_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    # =====================================================
    # TAX DETAILS
    # =====================================================

    cgst_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    sgst_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    cess_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    # =====================================================
    # OVERALL DISCOUNT
    # =====================================================

    overall_discount_type = Column(
        String(20),
        nullable=True,
    )

    overall_discount_value = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    overall_discount_amount = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    # =====================================================
    # FINAL BILL AMOUNTS
    # =====================================================

    grand_total = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    amount_paid = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    balance_due = Column(
        Numeric(14, 2),
        nullable=False,
        server_default=text("0"),
    )

    payment_status = Column(
        String(20),
        nullable=False,
        server_default=text("'unpaid'"),
    )

    # =====================================================
    # TIMESTAMPS
    # =====================================================

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # =====================================================
    # DATABASE CONSTRAINTS AND INDEXES
    # =====================================================

    __table_args__ = (
        CheckConstraint(
            """
            overall_discount_type IS NULL
            OR overall_discount_type IN ('fixed', 'percentage')
            """,
            name="ck_medicine_invoice_discount_type",
        ),

        CheckConstraint(
            """
            (
                overall_discount_type IS NULL
                AND overall_discount_value = 0
                AND overall_discount_amount = 0
            )
            OR
            (
                overall_discount_type = 'fixed'
                AND overall_discount_value >= 0
            )
            OR
            (
                overall_discount_type = 'percentage'
                AND overall_discount_value BETWEEN 0 AND 100
            )
            """,
            name="ck_medicine_invoice_discount_value",
        ),

        CheckConstraint(
            """
            payment_status IN ('unpaid', 'partial', 'paid')
            """,
            name="ck_medicine_invoice_payment_status",
        ),

        CheckConstraint(
            """
            subtotal >= 0
            AND item_discount_total >= 0
            AND taxable_total >= 0
            AND cgst_total >= 0
            AND sgst_total >= 0
            AND cess_total >= 0
            AND overall_discount_value >= 0
            AND overall_discount_amount >= 0
            AND grand_total >= 0
            AND amount_paid >= 0
            AND balance_due >= 0
            """,
            name="ck_medicine_invoice_amounts",
        ),

        Index(
            "ix_medicine_invoices_patient_id",
            "patient_id",
        ),

        Index(
            "ix_medicine_invoices_doctor_id",
            "doctor_id",
        ),

        Index(
            "ix_medicine_invoices_invoice_date",
            "invoice_date",
        ),
    )
