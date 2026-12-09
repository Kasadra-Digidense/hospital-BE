# # app/models/invoice.py


# models/invoice.py
# models/invoice.py

from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship

from models.base import Base


class Invoice(Base):

    __tablename__ = "invoices"

    __table_args__ = (
        CheckConstraint(
            "(billing_type IS NULL AND op_visit_id IS NULL AND ip_admission_id IS NULL) "
            "OR (billing_type = 'OP' AND op_visit_id IS NOT NULL AND ip_admission_id IS NULL) "
            "OR (billing_type = 'IP' AND ip_admission_id IS NOT NULL AND op_visit_id IS NULL)",
            name="ck_invoice_billing_encounter",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)

    billing_type = Column(String, nullable=True)
    op_visit_id = Column(Integer, ForeignKey("op_visits.id", ondelete="RESTRICT"), nullable=True, unique=True, index=True)
    ip_admission_id = Column(Integer, ForeignKey("ip_admissions.id", ondelete="RESTRICT"), nullable=True, unique=True, index=True)

    admission_date = Column(Date, nullable=True)
    discharge_date = Column(Date, nullable=True)

    consultant = Column(String, nullable=False)


    bill_no = Column(String, nullable=False, unique=True, index=True)

    room_total = Column(Float, default=0)
    treatment_total = Column(Float, default=0)
    extra_total = Column(Float, default=0)

    advance_amount = Column(Float, default=0)
    discount = Column(Float, default=0)

    gross_total = Column(Float, default=0)
    total_paid = Column(Float, default=0)
    balance = Column(Float, default=0)

    # RELATIONSHIPS
    patient = relationship("Patient", back_populates="invoices")
    op_visit = relationship("OPVisit", back_populates="invoices")
    ip_admission = relationship("IPAdmission", back_populates="invoices")

    room_charges = relationship(
        "InvoiceRoomCharge",
        back_populates="invoice"
    )

    treatment_charges = relationship(
        "InvoiceTreatmentCharge",
        back_populates="invoice"
    )

    additional_charges = relationship(
        "InvoiceAdditionalCharge",
        back_populates="invoice"
    )

    payments = relationship(
        "InvoicePayment",
        back_populates="invoice"
    )











# from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
# from sqlalchemy.orm import relationship
# from database import Base


# class Invoice(Base):
#     __tablename__ = "invoices"

#     id = Column(Integer, primary_key=True, index=True)

#     patient_id = Column(Integer, ForeignKey("patients.id"))

#     bill_no = Column(String, unique=True)

#     admission_date = Column(Date)
#     discharge_date = Column(Date)

#     consultant = Column(String)

#     room_type = Column(String)
#     room_number = Column(String)

#     gross_total = Column(Float, default=0)
#     paid_total = Column(Float, default=0)
#     balance_total = Column(Float, default=0)

#     room_charges = relationship(
#         "InvoiceRoomCharge",
#         back_populates="invoice",
#         cascade="all, delete"
#     )

#     treatment_charges = relationship(
#         "InvoiceTreatmentCharge",
#         back_populates="invoice",
#         cascade="all, delete"
#     )

#     additional_charges = relationship(
#         "InvoiceAdditionalCharge",
#         back_populates="invoice",
#         cascade="all, delete"
#     )

#     payments = relationship(
#         "InvoicePayment",
#         back_populates="invoice",
#         cascade="all, delete"
#     )