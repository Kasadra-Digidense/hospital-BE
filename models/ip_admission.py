from sqlalchemy import Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from models.base import Base


class IPAdmission(Base):
    __tablename__ = "ip_admissions"

    id = Column(Integer, primary_key=True, index=True)
    ip_number = Column(String, nullable=False, unique=True, index=True)
    admission_date = Column(Date, nullable=False)
    discharge_date = Column(Date, nullable=True)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=True, index=True)

    patient = relationship("Patient", back_populates="ip_admissions")
    doctor = relationship("Doctor", back_populates="ip_admissions")
    invoices = relationship("Invoice", back_populates="ip_admission")
