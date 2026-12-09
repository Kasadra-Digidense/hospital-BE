# models/doctor.py

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from models.base import Base


class Doctor(Base):

    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)

    doctor_name = Column(String, nullable=False)

    op_visits = relationship("OPVisit", back_populates="doctor")
    ip_admissions = relationship("IPAdmission", back_populates="doctor")