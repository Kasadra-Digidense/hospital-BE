
from fastapi import APIRouter, Depends, status, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import get_session

from schemas.medical_bill.medicine import (
    MedicineCreateSchema,
    MedicineResponseSchema,
    MedicineUpdateSchema,
    MedicineStatusUpdateSchema
)

from services.medical_bill.medicine_service import (
    create_medicine,
    get_all_medicines,
    get_medicine_by_id,
    update_medicine,
    update_medicine_status,
    delete_medicine
)



router = APIRouter(
    prefix="/medical-bill/medicines",
    tags=["Medical Bill - Medicines"]
)


@router.post(
    "/",
    response_model=MedicineResponseSchema,
    status_code=status.HTTP_201_CREATED
)
async def create_medicine_route(
    medicine_data: MedicineCreateSchema,
    db: AsyncSession = Depends(get_session)
):
    return await create_medicine(db, medicine_data)




# ====================================
# GET Medicine
# ====================================


@router.get("/")
async def get_medicines_route(
    search: str = Query(default=None),
    status_filter: str = Query(default="all", alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_session)
):
    if status_filter not in ["all", "active", "inactive"]:
        # from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Status must be all, active, or inactive"
        )

    return await get_all_medicines(
        db=db,
        search=search,
        status_filter=status_filter,
        page=page,
        page_size=page_size
    )
    
    

# ====================================
# GET Medicine By ID
# ====================================

@router.get("/{medicine_id}", response_model=MedicineResponseSchema)
async def get_medicine_by_id_route(
    medicine_id: int,
    db: AsyncSession = Depends(get_session)
):
    medicine = await get_medicine_by_id(
        db=db,
        medicine_id=medicine_id
    )

    if medicine is None:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    return medicine



# ====================================
# PUT Update Medicine
# ====================================

@router.put("/{medicine_id}", response_model=MedicineResponseSchema)
async def update_medicine_route(
    medicine_id: int,
    medicine_data: MedicineUpdateSchema,
    db: AsyncSession = Depends(get_session)
):
    medicine = await update_medicine(
        db=db,
        medicine_id=medicine_id,
        medicine_data=medicine_data
    )

    if medicine is None:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    return medicine



# ====================================
# PATCH Activate / Deactivate Medicine
# ====================================

@router.patch(
    "/{medicine_id}/status",
    response_model=MedicineResponseSchema
)
async def update_medicine_status_route(
    medicine_id: int,
    status_data: MedicineStatusUpdateSchema,
    db: AsyncSession = Depends(get_session)
):
    medicine = await update_medicine_status(
        db=db,
        medicine_id=medicine_id,
        is_active=status_data.is_active
    )

    if medicine is None:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    return medicine



# ====================================
# DELETE Medicine Permanently
# ====================================

@router.delete("/{medicine_id}")
async def delete_medicine_route(
    medicine_id: int,
    db: AsyncSession = Depends(get_session)
):
    result = await delete_medicine(
        db=db,
        medicine_id=medicine_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    return {
        "message": "Medicine deleted successfully",
        "medicine_id": medicine_id
    }
