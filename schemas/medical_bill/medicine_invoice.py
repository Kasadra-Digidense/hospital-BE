
from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# =====================================================
# MEDICINE INVOICE ITEM REQUEST
# =====================================================

class MedicineInvoiceItemCreateSchema(BaseModel):
    medicine_id: int = Field(..., gt=0)

    # Current sale rate selected/edited in the invoice UI
    sale_rate: Decimal = Field(
        ...,
        gt=0,
        max_digits=14,
        decimal_places=2,
    )

    quantity: Decimal = Field(
        default=Decimal("1"),
        gt=0,
        max_digits=12,
        decimal_places=3,
    )

    # Fixed amount discount for this item
    item_discount: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=14,
        decimal_places=2,
    )


# =====================================================
# MEDICINE INVOICE PAYMENT REQUEST
# =====================================================

class MedicineInvoicePaymentCreateSchema(BaseModel):
    amount: Decimal = Field(
        ...,
        gt=0,
        max_digits=14,
        decimal_places=2,
    )

    payment_method: Literal["Cash", "UPI", "Card"]

    reference_number: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    notes: Optional[str] = None


# =====================================================
# CREATE MEDICINE INVOICE REQUEST
# =====================================================

class MedicineInvoiceCreateSchema(BaseModel):
    patient_id: int = Field(..., gt=0)

    # Doctor selection is optional
    doctor_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    items: list[MedicineInvoiceItemCreateSchema] = Field(
        ...,
        min_length=1,
    )

    # Overall discount
    overall_discount_type: Optional[
        Literal["fixed", "percentage"]
    ] = None

    overall_discount_value: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    # Multiple payment entries are supported
    payments: list[MedicineInvoicePaymentCreateSchema] = Field(
        default_factory=list,
    )


# =====================================================
# MEDICINE INVOICE ITEM RESPONSE
# =====================================================

class MedicineInvoiceItemResponseSchema(BaseModel):
    id: int
    invoice_id: int
    medicine_id: int

    medicine_name: str
    hsn_code: Optional[str] = None
    unit: Optional[str] = None

    sale_rate: Decimal
    gst_rate: Decimal
    cess_rate: Decimal

    quantity: Decimal
    item_discount: Decimal

    taxable_amount: Decimal

    cgst_amount: Decimal
    sgst_amount: Decimal
    cess_amount: Decimal

    item_total: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =====================================================
# MEDICINE INVOICE PAYMENT RESPONSE
# =====================================================

class MedicineInvoicePaymentResponseSchema(BaseModel):
    id: int
    invoice_id: int

    amount: Decimal
    payment_method: str

    payment_date: datetime
    reference_number: Optional[str] = None
    notes: Optional[str] = None

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =====================================================
# MEDICINE INVOICE RESPONSE
# =====================================================

class MedicineInvoiceResponseSchema(BaseModel):
    id: int
    bill_no: str

    patient_id: int
    doctor_id: Optional[int] = None

    invoice_date: datetime

    subtotal: Decimal
    item_discount_total: Decimal
    taxable_total: Decimal

    cgst_total: Decimal
    sgst_total: Decimal
    cess_total: Decimal

    overall_discount_type: Optional[str] = None
    overall_discount_value: Decimal
    overall_discount_amount: Decimal

    grand_total: Decimal
    amount_paid: Decimal
    balance_due: Decimal

    payment_status: Literal["unpaid", "partial", "paid"]

    created_at: datetime
    updated_at: datetime

    items: list[MedicineInvoiceItemResponseSchema] = Field(
        default_factory=list,
    )

    payments: list[MedicineInvoicePaymentResponseSchema] = Field(
        default_factory=list,
    )

    model_config = ConfigDict(from_attributes=True)
