from sqlalchemy import Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from models.base import Base


class OPVisit(Base):
    __tablename__ = "op_visits"

    id = Column(Integer, primary_key=True, index=True)
    op_number = Column(String, nullable=False, unique=True, index=True)
    visit_date = Column(Date, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=True, index=True)

    patient = relationship("Patient", back_populates="op_visits")
    doctor = relationship("Doctor", back_populates="op_visits")
    invoices = relationship("Invoice", back_populates="op_visit")
