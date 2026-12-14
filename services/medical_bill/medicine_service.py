
from sqlalchemy.ext.asyncio import AsyncSession

from models.medical_bill.medicine import Medicine
from schemas.medical_bill.medicine import (
    MedicineCreateSchema,
    MedicineUpdateSchema
)



# ============================
# Create Medicine
# =============================

async def create_medicine(
    db: AsyncSession,
    medicine_data: MedicineCreateSchema
):
    try:
        # Convert validated schema data into a database model
        new_medicine = Medicine(
            **medicine_data.model_dump()
        )

        # Add medicine to the database session
        db.add(new_medicine)

        # Save the medicine in PostgreSQL
        await db.commit()

        # Get the generated ID and other database values
        await db.refresh(new_medicine)

        return new_medicine

    except Exception:
        await db.rollback()
        raise

# ==================================
# Get API 
# ===================================

async def get_all_medicines(
    db: AsyncSession,
    search: str = None,
    status_filter: str = "all",
    page: int = 1,
    page_size: int = 10
):
    from sqlalchemy import select, or_, func

    query = select(Medicine)

    # Search by medicine name or HSN code
    if search:
        search_term = f"%{search.strip()}%"
        query = query.where(
            or_(
                Medicine.name.ilike(search_term),
                Medicine.hsn_code.ilike(search_term)
            )
        )

    # Filter by active / inactive status
    if status_filter == "active":
        query = query.where(Medicine.is_active.is_(True))
    elif status_filter == "inactive":
        query = query.where(Medicine.is_active.is_(False))

    # Get total matching records before pagination
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Pagination
    offset = (page - 1) * page_size

    query = (
        query
        .order_by(Medicine.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    result = await db.execute(query)
    medicines = result.scalars().all()

    return {
        "items": medicines,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 0
    }
    
    

# ==================================
# Get Medicine By ID
# ==================================

async def get_medicine_by_id(
    db: AsyncSession,
    medicine_id: int
):
    from sqlalchemy import select

    query = select(Medicine).where(
        Medicine.id == medicine_id
    )

    result = await db.execute(query)

    return result.scalar_one_or_none()



# ==================================
# Update Medicine
# ==================================

async def update_medicine(
    db: AsyncSession,
    medicine_id: int,
    medicine_data: MedicineUpdateSchema
):
    try:
        medicine = await get_medicine_by_id(
            db=db,
            medicine_id=medicine_id
        )

        if medicine is None:
            return None

        update_data = medicine_data.model_dump()

        for field, value in update_data.items():
            setattr(medicine, field, value)

        await db.commit()
        await db.refresh(medicine)

        return medicine

    except Exception:
        await db.rollback()
        raise



# ==================================
# Activate / Deactivate Medicine
# ==================================

async def update_medicine_status(
    db: AsyncSession,
    medicine_id: int,
    is_active: bool
):
    try:
        medicine = await get_medicine_by_id(
            db=db,
            medicine_id=medicine_id
        )

        if medicine is None:
            return None

        medicine.is_active = is_active

        await db.commit()
        await db.refresh(medicine)

        return medicine

    except Exception:
        await db.rollback()
        raise



# ==================================
# Delete Medicine Permanently
# ==================================

async def delete_medicine(
    db: AsyncSession,
    medicine_id: int
):
    try:
        medicine = await get_medicine_by_id(
            db=db,
            medicine_id=medicine_id
        )

        if medicine is None:
            return None

        await db.delete(medicine)
        await db.commit()

        return True

    except Exception:
        await db.rollback()
        raise
