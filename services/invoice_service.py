# app/services/invoice_service.py

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.doctor import Doctor
from models.invoice import Invoice
from models.invoice_room_charge import InvoiceRoomCharge
from models.invoice_treatment_charge import InvoiceTreatmentCharge
from models.invoice_additional_charges import InvoiceAdditionalCharge
from models.invoice_payment import InvoicePayment
from models.ip_admission import IPAdmission
from models.op_visit import OPVisit
from models.patient import Patient
from models.room import Room
from models.treatment import Treatment
from services.numbering_service import (
    allocate_bill_number,
    allocate_encounter_number,
    today_in_kolkata,
)


async def create_invoice_service(payload, db: AsyncSession):
    try:
        patient_result = await db.execute(
            select(Patient).where(Patient.id == payload.patient_id)
        )
        patient = patient_result.scalar_one_or_none()
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient not found")

        if payload.doctor_id is None:
            raise HTTPException(status_code=422, detail="Doctor is required")

        doctor_result = await db.execute(
            select(Doctor).where(Doctor.id == payload.doctor_id)
        )
        doctor = doctor_result.scalar_one_or_none()
        if doctor is None:
            raise HTTPException(status_code=404, detail="Doctor not found")

        for room_charge in payload.room_charges:
            room_result = await db.execute(select(Room).where(Room.id == room_charge.room_id))
            if room_result.scalar_one_or_none() is None:
                raise HTTPException(status_code=404, detail="Room not found")

        for treatment_charge in payload.treatment_charges:
            treatment_result = await db.execute(select(Treatment).where(Treatment.id == treatment_charge.treatment_id))
            if treatment_result.scalar_one_or_none() is None:
                raise HTTPException(status_code=404, detail="Treatment not found")

        op_visit = None
        ip_admission = None

        if payload.billing_type == "OP":
            visit_date = payload.visit_date or today_in_kolkata()
            op_number = await allocate_encounter_number(db, "OP", visit_date)
            op_visit = OPVisit(
                op_number=op_number,
                visit_date=visit_date,
                patient_id=patient.id,
                doctor_id=doctor.id,
            )
            db.add(op_visit)
            await db.flush()
            admission_date = None
            discharge_date = None

        elif payload.billing_type == "IP":
            if payload.admission_date is None:
                raise HTTPException(status_code=422, detail="IP admission date is required")

            ip_number = await allocate_encounter_number(db, "IP", payload.admission_date)
            ip_admission = IPAdmission(
                ip_number=ip_number,
                admission_date=payload.admission_date,
                discharge_date=payload.discharge_date,
                patient_id=patient.id,
                doctor_id=doctor.id,
            )
            db.add(ip_admission)
            await db.flush()
            admission_date = ip_admission.admission_date
            discharge_date = ip_admission.discharge_date

        else:
            raise HTTPException(status_code=422, detail="Invalid billing type")

        if op_visit is not None and op_visit.patient_id != patient.id:
            raise HTTPException(status_code=422, detail="OP visit patient mismatch")
        if ip_admission is not None and ip_admission.patient_id != patient.id:
            raise HTTPException(status_code=422, detail="IP admission patient mismatch")

        bill_no = await allocate_bill_number(db)
        

        # =========================
        # CREATE MAIN INVOICE
        # =========================
        invoice = Invoice(
            patient_id=patient.id,
            billing_type=payload.billing_type,
            op_visit_id=op_visit.id if op_visit is not None else None,
            ip_admission_id=ip_admission.id if ip_admission is not None else None,
            admission_date=admission_date,
            discharge_date=discharge_date,

            consultant=payload.consultant,

            bill_no=bill_no,

            advance_amount=payload.advance_amount,
            discount=payload.discount,
            
            room_total=payload.room_total,
            treatment_total=payload.treatment_total,
            extra_total=payload.extra_total,

            gross_total=payload.gross_total,
            total_paid=payload.total_paid,
            balance=payload.balance,
        )

        db.add(invoice)
        await db.flush()

        # =========================
        # SAVE ROOM CHARGES
        # =========================
        for room in payload.room_charges:

            room_obj = InvoiceRoomCharge(
                invoice_id=invoice.id,

                room_id=room.room_id,
                days=room.days,
                rate=room.rate,
                amount=room.amount,
            )

            db.add(room_obj)

        # =========================
        # SAVE TREATMENT CHARGES
        # =========================
        for treatment in payload.treatment_charges:

            treatment_obj = InvoiceTreatmentCharge(
                invoice_id=invoice.id,

                treatment_id=treatment.treatment_id,
                qty=treatment.qty,
                rate=treatment.rate,
                amount=treatment.amount,
            )

            db.add(treatment_obj)

        # =========================
        # SAVE ADDITIONAL CHARGES
        # =========================
        for charge in payload.additional_charges:

            charge_obj = InvoiceAdditionalCharge(
                invoice_id=invoice.id,

                charge_type=charge.type,
                quantity=charge.quantity,
                unit_price=charge.unit_price,
                total=charge.total,
            )

            db.add(charge_obj)

        # =========================
        # SAVE PAYMENTS
        # =========================
        for payment in payload.payments:

            payment_obj = InvoicePayment(
                invoice_id=invoice.id,

                method=payment.method,
                amount=payment.amount,
            )

            db.add(payment_obj)

        await db.commit()
        await db.refresh(invoice)

        return {
            "success": True,
            "message": "Invoice created successfully",

            "invoice": {
                "invoice_id": invoice.id,
                "bill_no": invoice.bill_no,

                "patient_id": invoice.patient_id,
                "billing_type": invoice.billing_type,
                "op_visit_id": invoice.op_visit_id,
                "ip_admission_id": invoice.ip_admission_id,
                "op_number": op_visit.op_number if op_visit is not None else None,
                "ip_number": ip_admission.ip_number if ip_admission is not None else None,
                "visit_date": op_visit.visit_date if op_visit is not None else None,

                "admission_date": invoice.admission_date,
                "discharge_date": invoice.discharge_date,

                "room_total": invoice.room_total,
                "treatment_total": invoice.treatment_total,
                "extra_total": invoice.extra_total,

                "gross_total": invoice.gross_total,
                "total_paid": invoice.total_paid,
                "balance": invoice.balance,
            }
        }

    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Invoice could not be created")