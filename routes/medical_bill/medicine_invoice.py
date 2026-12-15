
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import get_session

from schemas.medical_bill.medicine_invoice import (
    MedicineInvoiceCreateSchema,
    MedicineInvoiceResponseSchema,
)

from services.medical_bill.medicine_invoice_service import (
    create_medicine_invoice_service,
)


router = APIRouter(
    prefix="/medical-bill/invoices",
    tags=["Medical Bill - Invoices"],
)


# =====================================================
# CREATE MEDICINE INVOICE
# =====================================================

@router.post(
    "/",
    response_model=MedicineInvoiceResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_medicine_invoice(
    invoice_data: MedicineInvoiceCreateSchema,
    db: AsyncSession = Depends(get_session),
):
    return await create_medicine_invoice_service(
        invoice_data,
        db,
    )
