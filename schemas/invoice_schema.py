# app/schemas/invoice_schema.py

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import date


class RoomChargeSchema(BaseModel):
    room_id: int
    days: int = Field(default=1, ge=1)
    rate: float = Field(default=0, ge=0)
    amount: float = Field(default=0, ge=0)


class TreatmentChargeSchema(BaseModel):
    treatment_id: int
    qty: int = Field(default=1, ge=1)
    rate: float = Field(default=0, ge=0)
    amount: float = Field(default=0, ge=0)


class AdditionalChargeSchema(BaseModel):
    type: str
    quantity: int = Field(default=1, ge=1)
    unit_price: float = Field(default=0, ge=0)
    total: float = Field(default=0, ge=0)


class PaymentSchema(BaseModel):
    method: str
    amount: float = Field(default=0, ge=0)


class InvoiceCreateSchema(BaseModel):
    patient_id: int
    billing_type: Literal["OP", "IP"]
    doctor_id: int

    visit_date: Optional[date] = None
    admission_date: Optional[date] = None
    discharge_date: Optional[date] = None

    consultant: str

    advance_amount: float = Field(default=0, ge=0)
    discount: float = Field(default=0, ge=0)
    room_total: float = Field(default=0, ge=0)
    treatment_total: float = Field(default=0, ge=0)
    extra_total: float = Field(default=0, ge=0)
    gross_total: float = Field(default=0, ge=0)
    total_paid: float = Field(default=0, ge=0)
    balance: float = Field(default=0)

    room_charges: List[RoomChargeSchema] = Field(default_factory=list)
    treatment_charges: List[TreatmentChargeSchema] = Field(default_factory=list)
    additional_charges: List[AdditionalChargeSchema] = Field(default_factory=list)
    payments: List[PaymentSchema] = Field(default_factory=list)