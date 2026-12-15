
BEGIN;

-- =====================================================
-- 1. MEDICINE INVOICES
-- =====================================================

CREATE TABLE IF NOT EXISTS public.medicine_invoices (
    id BIGSERIAL PRIMARY KEY,

    bill_no VARCHAR(50) NOT NULL UNIQUE,

    -- Existing patient and doctor references
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NULL,

    invoice_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Bill amount summary
    subtotal NUMERIC(14, 2) NOT NULL DEFAULT 0,
    item_discount_total NUMERIC(14, 2) NOT NULL DEFAULT 0,
    taxable_total NUMERIC(14, 2) NOT NULL DEFAULT 0,

    -- Fixed tax totals
    cgst_total NUMERIC(14, 2) NOT NULL DEFAULT 0,
    sgst_total NUMERIC(14, 2) NOT NULL DEFAULT 0,
    cess_total NUMERIC(14, 2) NOT NULL DEFAULT 0,

    -- Overall discount
    overall_discount_type VARCHAR(20) NULL,
    overall_discount_value NUMERIC(14, 2) NOT NULL DEFAULT 0,
    overall_discount_amount NUMERIC(14, 2) NOT NULL DEFAULT 0,

    -- Final bill amounts
    grand_total NUMERIC(14, 2) NOT NULL DEFAULT 0,
    amount_paid NUMERIC(14, 2) NOT NULL DEFAULT 0,
    balance_due NUMERIC(14, 2) NOT NULL DEFAULT 0,

    payment_status VARCHAR(20) NOT NULL DEFAULT 'unpaid',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Patient relationship
    CONSTRAINT fk_medicine_invoice_patient
        FOREIGN KEY (patient_id)
        REFERENCES public.patients(id)
        ON DELETE RESTRICT,

    -- Optional doctor relationship
    CONSTRAINT fk_medicine_invoice_doctor
        FOREIGN KEY (doctor_id)
        REFERENCES public.doctors(id)
        ON DELETE RESTRICT,

    -- Discount type validation
    CONSTRAINT ck_medicine_invoice_discount_type
        CHECK (
            overall_discount_type IS NULL
            OR overall_discount_type IN ('fixed', 'percentage')
        ),

    -- Discount value consistency
    CONSTRAINT ck_medicine_invoice_discount_value
        CHECK (
            (
                overall_discount_type IS NULL
                AND overall_discount_value = 0
                AND overall_discount_amount = 0
            )
            OR
            (
                overall_discount_type = 'fixed'
                AND overall_discount_value >= 0
            )
            OR
            (
                overall_discount_type = 'percentage'
                AND overall_discount_value BETWEEN 0 AND 100
            )
        ),

    -- Payment status validation
    CONSTRAINT ck_medicine_invoice_payment_status
        CHECK (
            payment_status IN ('unpaid', 'partial', 'paid')
        ),

    -- Non-negative amount validation
    CONSTRAINT ck_medicine_invoice_amounts
        CHECK (
            subtotal >= 0
            AND item_discount_total >= 0
            AND taxable_total >= 0
            AND cgst_total >= 0
            AND sgst_total >= 0
            AND cess_total >= 0
            AND overall_discount_value >= 0
            AND overall_discount_amount >= 0
            AND grand_total >= 0
            AND amount_paid >= 0
            AND balance_due >= 0
        )
);


-- =====================================================
-- 2. MEDICINE INVOICE ITEMS
-- =====================================================

CREATE TABLE IF NOT EXISTS public.medicine_invoice_items (
    id BIGSERIAL PRIMARY KEY,

    invoice_id BIGINT NOT NULL,
    medicine_id INTEGER NOT NULL,

    -- Medicine snapshots
    medicine_name VARCHAR(255) NOT NULL,
    hsn_code VARCHAR(50) NULL,
    unit VARCHAR(50) NULL,

    sale_rate NUMERIC(14, 2) NOT NULL,
    gst_rate NUMERIC(5, 2) NOT NULL DEFAULT 0,
    cess_rate NUMERIC(5, 2) NOT NULL DEFAULT 0,

    quantity NUMERIC(12, 3) NOT NULL DEFAULT 1,
    item_discount NUMERIC(14, 2) NOT NULL DEFAULT 0,

    taxable_amount NUMERIC(14, 2) NOT NULL DEFAULT 0,

    -- Tax amounts captured when medicine is first added
    cgst_amount NUMERIC(14, 2) NOT NULL DEFAULT 0,
    sgst_amount NUMERIC(14, 2) NOT NULL DEFAULT 0,
    cess_amount NUMERIC(14, 2) NOT NULL DEFAULT 0,

    item_total NUMERIC(14, 2) NOT NULL DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Invoice relationship
    CONSTRAINT fk_medicine_invoice_item_invoice
        FOREIGN KEY (invoice_id)
        REFERENCES public.medicine_invoices(id)
        ON DELETE RESTRICT,

    -- Medicine relationship
    CONSTRAINT fk_medicine_invoice_item_medicine
        FOREIGN KEY (medicine_id)
        REFERENCES public.medicines(id)
        ON DELETE RESTRICT,

    -- Item value validation
    CONSTRAINT ck_medicine_invoice_item_values
        CHECK (
            sale_rate >= 0
            AND gst_rate >= 0
            AND cess_rate >= 0
            AND quantity > 0
            AND item_discount >= 0
            AND taxable_amount >= 0
            AND cgst_amount >= 0
            AND sgst_amount >= 0
            AND cess_amount >= 0
            AND item_total >= 0
        )
);


-- =====================================================
-- 3. MEDICINE INVOICE PAYMENTS
-- =====================================================

CREATE TABLE IF NOT EXISTS public.medicine_invoice_payments (
    id BIGSERIAL PRIMARY KEY,

    invoice_id BIGINT NOT NULL,

    amount NUMERIC(14, 2) NOT NULL,

    payment_method VARCHAR(30) NOT NULL,

    payment_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    reference_number VARCHAR(100) NULL,
    notes TEXT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Invoice relationship
    CONSTRAINT fk_medicine_invoice_payment_invoice
        FOREIGN KEY (invoice_id)
        REFERENCES public.medicine_invoices(id)
        ON DELETE RESTRICT,

    -- Payment validation
    CONSTRAINT ck_medicine_invoice_payment_amount
        CHECK (amount > 0),

    CONSTRAINT ck_medicine_invoice_payment_method
        CHECK (
            payment_method IN ('Cash', 'UPI', 'Card')
        )
);


-- =====================================================
-- 4. MEDICINE INVOICE NUMBER COUNTERS
-- =====================================================

CREATE TABLE IF NOT EXISTS public.medicine_invoice_number_counters (
    business_year INTEGER PRIMARY KEY,

    last_number BIGINT NOT NULL DEFAULT 0,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_medicine_invoice_counter_year
        CHECK (business_year >= 2000),

    CONSTRAINT ck_medicine_invoice_counter_number
        CHECK (last_number >= 0)
);


-- =====================================================
-- 5. INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS ix_medicine_invoices_patient_id
    ON public.medicine_invoices(patient_id);

CREATE INDEX IF NOT EXISTS ix_medicine_invoices_doctor_id
    ON public.medicine_invoices(doctor_id);

CREATE INDEX IF NOT EXISTS ix_medicine_invoices_invoice_date
    ON public.medicine_invoices(invoice_date);

CREATE INDEX IF NOT EXISTS ix_medicine_invoice_items_invoice_id
    ON public.medicine_invoice_items(invoice_id);

CREATE INDEX IF NOT EXISTS ix_medicine_invoice_items_medicine_id
    ON public.medicine_invoice_items(medicine_id);

CREATE INDEX IF NOT EXISTS ix_medicine_invoice_payments_invoice_id
    ON public.medicine_invoice_payments(invoice_id);


COMMIT;
