from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


BUSINESS_TIME_ZONE = ZoneInfo("Asia/Kolkata")


async def allocate_encounter_number(
    db: AsyncSession,
    encounter_type: str,
    business_date: date,
) -> str:
    if encounter_type not in {"OP", "IP"}:
        raise ValueError("Encounter type must be OP or IP")

    result = await db.execute(
        text("""
            INSERT INTO encounter_number_counters
                (encounter_type, business_year, last_number)
            VALUES (:encounter_type, :business_year, 1)
            ON CONFLICT (encounter_type, business_year)
            DO UPDATE
            SET last_number = encounter_number_counters.last_number + 1
            RETURNING last_number
        """),
        {
            "encounter_type": encounter_type,
            "business_year": business_date.year,
        },
    )
    sequence = result.scalar_one()
    return f"{encounter_type}-{business_date.year}-{sequence:06d}"


async def allocate_bill_number(db: AsyncSession) -> str:
    result = await db.execute(text("SELECT nextval('invoice_bill_seq')::bigint"))
    return f"BILL-{result.scalar_one():06d}"


async def allocate_medicine_bill_number(
    db: AsyncSession,
    business_date: date,
) -> str:
    result = await db.execute(
        text("""
            INSERT INTO public.medicine_invoice_number_counters
                (business_year, last_number)
            VALUES (:business_year, 1)
            ON CONFLICT (business_year)
            DO UPDATE
            SET
                last_number =
                    public.medicine_invoice_number_counters.last_number + 1,
                updated_at = CURRENT_TIMESTAMP
            RETURNING last_number
        """),
        {
            "business_year": business_date.year,
        },
    )

    sequence = result.scalar_one()

    return f"MED-{business_date.year}-{sequence:06d}"



async def allocate_mrd_number(db: AsyncSession) -> str:
    result = await db.execute(text("SELECT nextval('patient_mrd_seq')::bigint"))
    return f"MRD-{result.scalar_one():06d}"


def today_in_kolkata() -> date:
    return datetime.now(BUSINESS_TIME_ZONE).date()


