
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import patient, login, treatment, rooms, invoice, doctor
from routes.medical_bill import medicine as medical_medicine
from routes.medical_bill.medicine_invoice import router as medicine_invoice_router

# IMPORTANT: import models so tables register
from models.patient import Patient
from models.room import Room
from models.treatment import Treatment
from models.invoice import Invoice
from models.invoice_room_charge import InvoiceRoomCharge
from models.invoice_treatment_charge import InvoiceTreatmentCharge
from models.invoice_additional_charges import InvoiceAdditionalCharge
from models.invoice_payment import InvoicePayment
from models.op_visit import OPVisit
from models.ip_admission import IPAdmission
from models.doctor import Doctor

# Medicine Management Model
from models.medical_bill.medicine import Medicine

# Medicine Billing Models
from models.medical_bill.medicine_invoice import MedicineInvoice
from models.medical_bill.medicine_invoice_item import MedicineInvoiceItem
from models.medical_bill.medicine_invoice_payment import MedicineInvoicePayment
from models.medical_bill.medicine_invoice_counter import MedicineInvoiceNumberCounter

from database.db import AsyncSessionLocal, init_db
from seeders.seed_treatments import seed_treatments
from seeders.seed_rooms import seed_rooms


app = FastAPI(
    title="Ayurvedic",
    version="1.0.0",
    docs_url="/docs",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(patient.router)
app.include_router(login.router)
app.include_router(treatment.router)
app.include_router(rooms.router)
app.include_router (invoice.router)
app.include_router(doctor.router)
app.include_router(medical_medicine.router)
app.include_router(medicine_invoice_router)


@app.get("/")
def root():
    return {"message": "Ayurvedic API Running 🌿"}


@app.on_event("startup")
async def on_startup():
    await init_db()

    async with AsyncSessionLocal() as session:
        await seed_treatments(session)
        await seed_rooms(session)
