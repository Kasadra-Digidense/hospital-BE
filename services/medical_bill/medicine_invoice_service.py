
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.patient import Patient
from models.doctor import Doctor
from models.medical_bill.medicine import Medicine
from models.medical_bill.medicine_invoice import MedicineInvoice
from models.medical_bill.medicine_invoice_item import MedicineInvoiceItem
from models.medical_bill.medicine_invoice_payment import MedicineInvoicePayment

from services.numbering_service import (
    allocate_medicine_bill_number,
    today_in_kolkata,
)


# =====================================================
# MONEY CALCULATION
# =====================================================

TWO_DECIMAL_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def to_decimal(value) -> Decimal:
    return Decimal(str(value))


def money(value: Decimal) -> Decimal:
    return value.quantize(
        TWO_DECIMAL_PLACES,
        rounding=ROUND_HALF_UP,
    )


# =====================================================
# CREATE MEDICINE INVOICE
# =====================================================

async def create_medicine_invoice_service(
    payload,
    db: AsyncSession,
):

    try:

        # -------------------------------------------------
        # 1. VALIDATE PATIENT
        # -------------------------------------------------

        patient_result = await db.execute(
            select(Patient).where(
                Patient.id == payload.patient_id
            )
        )

        patient = patient_result.scalar_one_or_none()

        if patient is None:
            raise HTTPException(
                status_code=404,
                detail="Patient not found.",
            )

        # -------------------------------------------------
        # 2. VALIDATE OPTIONAL DOCTOR
        # -------------------------------------------------

        if payload.doctor_id is not None:

            doctor_result = await db.execute(
                select(Doctor).where(
                    Doctor.id == payload.doctor_id
                )
            )

            doctor = doctor_result.scalar_one_or_none()

            if doctor is None:
                raise HTTPException(
                    status_code=404,
                    detail="Doctor not found.",
                )

        # -------------------------------------------------
        # 3. PREPARE INVOICE TOTALS
        # -------------------------------------------------

        subtotal = ZERO
        item_discount_total = ZERO
        taxable_total = ZERO

        cgst_total = ZERO
        sgst_total = ZERO
        cess_total = ZERO

        invoice_items = []

        # -------------------------------------------------
        # 4. PROCESS EACH MEDICINE
        # -------------------------------------------------

        for item_payload in payload.items:

            medicine_result = await db.execute(
                select(Medicine).where(
                    Medicine.id == item_payload.medicine_id
                )
            )

            medicine = medicine_result.scalar_one_or_none()

            if medicine is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Medicine ID {item_payload.medicine_id} not found.",
                )

            if not medicine.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=f"{medicine.name} is inactive and cannot be billed.",
                )

            # Use medicine master data for the authoritative unit price
            sale_rate = money(
                to_decimal(medicine.sale_rate)
            )

            quantity = to_decimal(
                item_payload.quantity
            )

            item_discount = money(
                to_decimal(item_payload.item_discount)
            )

            # Current subtotal = sale rate × quantity
            line_subtotal = money(
                sale_rate * quantity
            )

            if item_discount > line_subtotal:
                raise HTTPException(
                    status_code=400,
                    detail=f"Item discount cannot exceed the subtotal for {medicine.name}.",
                )

            # Taxable amount after item discount
            taxable_amount = money(
                line_subtotal - item_discount
            )

            # -------------------------------------------------
            # TAX SNAPSHOT
            # Tax is calculated from the current line taxable amount.
            # GST is split equally between CGST and SGST.
            # -------------------------------------------------

            gst_rate = to_decimal(medicine.gst_rate)
            cess_rate = to_decimal(medicine.cess_rate)

            cgst_amount = money(
                taxable_amount * gst_rate / Decimal("200")
            )

            sgst_amount = money(
                taxable_amount * gst_rate / Decimal("200")
            )

            cess_amount = money(
                taxable_amount * cess_rate / Decimal("100")
            )

            # Item total = taxable amount + captured taxes
            item_total = money(
                taxable_amount
                + cgst_amount
                + sgst_amount
                + cess_amount
            )

            # Add to invoice totals
            subtotal += line_subtotal
            item_discount_total += item_discount
            taxable_total += taxable_amount

            cgst_total += cgst_amount
            sgst_total += sgst_amount
            cess_total += cess_amount

            invoice_items.append(
                {
                    "medicine_id": medicine.id,
                    "medicine_name": medicine.name,
                    "hsn_code": medicine.hsn_code,
                    "unit": medicine.unit,
                    "sale_rate": sale_rate,
                    "gst_rate": gst_rate,
                    "cess_rate": cess_rate,
                    "quantity": quantity,
                    "item_discount": item_discount,
                    "taxable_amount": taxable_amount,
                    "cgst_amount": cgst_amount,
                    "sgst_amount": sgst_amount,
                    "cess_amount": cess_amount,
                    "item_total": item_total,
                }
            )

        # Final rounding of accumulated totals
        subtotal = money(subtotal)
        item_discount_total = money(item_discount_total)
        taxable_total = money(taxable_total)

        cgst_total = money(cgst_total)
        sgst_total = money(sgst_total)
        cess_total = money(cess_total)

        # -------------------------------------------------
        # 5. OVERALL DISCOUNT
        # Overall discount does not change item taxes.
        # -------------------------------------------------

        discount_type = payload.overall_discount_type

        discount_value = money(
            to_decimal(payload.overall_discount_value)
        )

        if discount_type is None:

            if discount_value != ZERO:
                raise HTTPException(
                    status_code=400,
                    detail="Overall discount type is required when discount value is provided.",
                )

            overall_discount_amount = ZERO

        elif discount_type == "fixed":

            overall_discount_amount = discount_value

        elif discount_type == "percentage":

            if discount_value > Decimal("100"):
                raise HTTPException(
                    status_code=400,
                    detail="Overall discount percentage cannot exceed 100.",
                )

            overall_discount_amount = money(
                taxable_total * discount_value / Decimal("100")
            )

        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid overall discount type.",
            )

        if overall_discount_amount > taxable_total:
            raise HTTPException(
                status_code=400,
                detail="Overall discount cannot exceed the taxable amount.",
            )

        # Grand total after overall discount (kept at full precision).
        unrounded_grand_total = money(
            taxable_total
            - overall_discount_amount
            + cgst_total
            + sgst_total
            + cess_total
        )

        # Only the final payable amount is rounded, to the nearest whole rupee.
        # Item amounts and every tax component above keep their precision.
        grand_total = unrounded_grand_total.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )

        # -------------------------------------------------
        # 6. PROCESS PAYMENTS
        # -------------------------------------------------

        payment_records = []
        amount_paid = ZERO

        for payment_payload in payload.payments:

            payment_amount = money(
                to_decimal(payment_payload.amount)
            )

            amount_paid += payment_amount

            payment_records.append(
                {
                    "amount": payment_amount,
                    "payment_method": payment_payload.payment_method,
                    "reference_number": payment_payload.reference_number,
                    "notes": payment_payload.notes,
                }
            )

        amount_paid = money(amount_paid)

        # Overpayment is allowed, so no upper limit is enforced here. A negative
        # balance is never stored; the excess is shown separately by the client.
        balance_due = money(
            grand_total - amount_paid
        )

        if balance_due < ZERO:
            balance_due = ZERO

        if amount_paid <= ZERO:
            payment_status = "unpaid"

        elif amount_paid < grand_total:
            payment_status = "partial"

        else:
            payment_status = "paid"

        # -------------------------------------------------
        # 7. GENERATE MEDICINE BILL NUMBER
        # -------------------------------------------------

        business_date = today_in_kolkata()

        bill_no = await allocate_medicine_bill_number(
            db,
            business_date,
        )

        # -------------------------------------------------
        # 8. CREATE INVOICE
        # -------------------------------------------------

        invoice = MedicineInvoice(
            bill_no=bill_no,
            patient_id=payload.patient_id,
            doctor_id=payload.doctor_id,
            subtotal=subtotal,
            item_discount_total=item_discount_total,
            taxable_total=taxable_total,
            cgst_total=cgst_total,
            sgst_total=sgst_total,
            cess_total=cess_total,
            overall_discount_type=discount_type,
            overall_discount_value=discount_value,
            overall_discount_amount=overall_discount_amount,
            grand_total=grand_total,
            amount_paid=amount_paid,
            balance_due=balance_due,
            payment_status=payment_status,
        )

        db.add(invoice)

        # Generate invoice ID before creating child records
        await db.flush()

        # -------------------------------------------------
        # 9. CREATE INVOICE ITEMS
        # -------------------------------------------------

        created_items = []

        for item_data in invoice_items:

            invoice_item = MedicineInvoiceItem(
                invoice_id=invoice.id,
                **item_data,
            )

            db.add(invoice_item)
            created_items.append(invoice_item)

        # -------------------------------------------------
        # 10. CREATE PAYMENT RECORDS
        # -------------------------------------------------

        created_payments = []

        for payment_data in payment_records:

            payment = MedicineInvoicePayment(
                invoice_id=invoice.id,
                **payment_data,
            )

            db.add(payment)
            created_payments.append(payment)

        # -------------------------------------------------
        # 11. SAVE ALL RECORDS IN ONE TRANSACTION
        # -------------------------------------------------

        await db.flush()

        # await db.commit()

        # Refresh database-generated values
        await db.refresh(invoice)

        for invoice_item in created_items:
            await db.refresh(invoice_item)

        for payment in created_payments:
            await db.refresh(payment)

        # -------------------------------------------------
        # 12. BUILD RESPONSE
        # -------------------------------------------------

        response_data = {
            "id": invoice.id,
            "bill_no": invoice.bill_no,
            "patient_id": invoice.patient_id,
            "doctor_id": invoice.doctor_id,
            "invoice_date": invoice.invoice_date,
            "subtotal": invoice.subtotal,
            "item_discount_total": invoice.item_discount_total,
            "taxable_total": invoice.taxable_total,
            "cgst_total": invoice.cgst_total,
            "sgst_total": invoice.sgst_total,
            "cess_total": invoice.cess_total,
            "overall_discount_type": invoice.overall_discount_type,
            "overall_discount_value": invoice.overall_discount_value,
            "overall_discount_amount": invoice.overall_discount_amount,
            "grand_total": invoice.grand_total,
            "amount_paid": invoice.amount_paid,
            "balance_due": invoice.balance_due,
            "payment_status": invoice.payment_status,
            "created_at": invoice.created_at,
            "updated_at": invoice.updated_at,

            "items": [
                {
                    "id": item.id,
                    "invoice_id": item.invoice_id,
                    "medicine_id": item.medicine_id,
                    "medicine_name": item.medicine_name,
                    "hsn_code": item.hsn_code,
                    "unit": item.unit,
                    "sale_rate": item.sale_rate,
                    "gst_rate": item.gst_rate,
                    "cess_rate": item.cess_rate,
                    "quantity": item.quantity,
                    "item_discount": item.item_discount,
                    "taxable_amount": item.taxable_amount,
                    "cgst_amount": item.cgst_amount,
                    "sgst_amount": item.sgst_amount,
                    "cess_amount": item.cess_amount,
                    "item_total": item.item_total,
                    "created_at": item.created_at,
                }
                for item in created_items
            ],

            "payments": [
                {
                    "id": payment.id,
                    "invoice_id": payment.invoice_id,
                    "amount": payment.amount,
                    "payment_method": payment.payment_method,
                    "payment_date": payment.payment_date,
                    "reference_number": payment.reference_number,
                    "notes": payment.notes,
                    "created_at": payment.created_at,
                }
                for payment in created_payments
            ],
        }
        
        await db.commit()

        return response_data

    except HTTPException:
        await db.rollback()
        raise

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to create medicine invoice because of a database constraint.",
        )

    except Exception:
        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while creating the medicine invoice.",
        )
