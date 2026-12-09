-- Migration 002: Legacy-compatible OP/IP billing and numbering
-- PostgreSQL migration for controlled deployment. This script does not execute data rewrites.
-- Legacy invoices: billing_type, op_visit_id, and ip_admission_id remain NULL.
-- Existing patient MRDs and bill_no values are preserved.

BEGIN;

-- Required table preconditions.
DO $$
BEGIN
    IF to_regclass('public.patients') IS NULL THEN
        RAISE EXCEPTION 'Precondition failed: public.patients does not exist';
    END IF;
    IF to_regclass('public.doctors') IS NULL THEN
        RAISE EXCEPTION 'Precondition failed: public.doctors does not exist';
    END IF;
    IF to_regclass('public.invoices') IS NULL THEN
        RAISE EXCEPTION 'Precondition failed: public.invoices does not exist';
    END IF;
    IF to_regclass('public.invoice_room_charges') IS NULL
       OR to_regclass('public.invoice_treatment_charges') IS NULL
       OR to_regclass('public.invoice_additional_charges') IS NULL
       OR to_regclass('public.invoice_payments') IS NULL THEN
        RAISE EXCEPTION 'Precondition failed: required invoice child tables do not exist';
    END IF;
END $$;

-- Stop if encounter tables exist with an incompatible unexpected shape.
DO $$
DECLARE
    op_columns text[];
    ip_columns text[];
BEGIN
    IF to_regclass('public.op_visits') IS NOT NULL THEN
        SELECT array_agg(column_name ORDER BY column_name)
        INTO op_columns
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'op_visits';
        IF NOT ('id' = ANY(op_columns) AND 'op_number' = ANY(op_columns)
                AND 'visit_date' = ANY(op_columns) AND 'patient_id' = ANY(op_columns)
                AND 'doctor_id' = ANY(op_columns)) THEN
            RAISE EXCEPTION 'Conflict: public.op_visits exists but lacks required columns';
        END IF;
    END IF;

    IF to_regclass('public.ip_admissions') IS NOT NULL THEN
        SELECT array_agg(column_name ORDER BY column_name)
        INTO ip_columns
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'ip_admissions';
        IF NOT ('id' = ANY(ip_columns) AND 'ip_number' = ANY(ip_columns)
                AND 'admission_date' = ANY(ip_columns) AND 'discharge_date' = ANY(ip_columns)
                AND 'patient_id' = ANY(ip_columns) AND 'doctor_id' = ANY(ip_columns)) THEN
            RAISE EXCEPTION 'Conflict: public.ip_admissions exists but lacks required columns';
        END IF;
    END IF;
END $$;

-- Validate legacy uniqueness and references before installing constraints.
DO $$
BEGIN
    IF EXISTS (
        SELECT bill_no FROM invoices
        WHERE bill_no IS NOT NULL
        GROUP BY bill_no HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'Precondition failed: duplicate invoice bill_no values exist';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM invoices i
        LEFT JOIN patients p ON p.id = i.patient_id
        WHERE i.patient_id IS NOT NULL AND p.id IS NULL
    ) THEN
        RAISE EXCEPTION 'Precondition failed: invoices contain orphan patient_id values';
    END IF;

    IF EXISTS (
        SELECT 1 FROM patients
        WHERE mrd_number IS NULL
           OR mrd_number !~ '^\\d+$'
    ) THEN
        RAISE EXCEPTION 'Conflict: existing patients.mrd_number values do not match the numeric format';
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS op_visits (
    id SERIAL PRIMARY KEY,
    op_number VARCHAR NOT NULL,
    visit_date DATE NOT NULL,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NULL
);

CREATE TABLE IF NOT EXISTS ip_admissions (
    id SERIAL PRIMARY KEY,
    ip_number VARCHAR NOT NULL,
    admission_date DATE NOT NULL,
    discharge_date DATE NULL,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NULL
);

-- Encounter foreign keys: restrictive behavior protects encounter history.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_op_visits_patient'
          AND conrelid = 'public.op_visits'::regclass
    ) THEN
        ALTER TABLE op_visits
            ADD CONSTRAINT fk_op_visits_patient
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_op_visits_doctor'
          AND conrelid = 'public.op_visits'::regclass
    ) THEN
        ALTER TABLE op_visits
            ADD CONSTRAINT fk_op_visits_doctor
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_ip_admissions_patient'
          AND conrelid = 'public.ip_admissions'::regclass
    ) THEN
        ALTER TABLE ip_admissions
            ADD CONSTRAINT fk_ip_admissions_patient
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_ip_admissions_doctor'
          AND conrelid = 'public.ip_admissions'::regclass
    ) THEN
        ALTER TABLE ip_admissions
            ADD CONSTRAINT fk_ip_admissions_doctor
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE RESTRICT;
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_op_visits_op_number ON op_visits(op_number);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ip_admissions_ip_number ON ip_admissions(ip_number);
CREATE INDEX IF NOT EXISTS ix_op_visits_patient_id ON op_visits(patient_id);
CREATE INDEX IF NOT EXISTS ix_op_visits_doctor_id ON op_visits(doctor_id);
CREATE INDEX IF NOT EXISTS ix_ip_admissions_patient_id ON ip_admissions(patient_id);
CREATE INDEX IF NOT EXISTS ix_ip_admissions_doctor_id ON ip_admissions(doctor_id);

-- Invoice legacy-compatible columns and nullable date storage.
ALTER TABLE invoices
    ADD COLUMN IF NOT EXISTS billing_type VARCHAR,
    ADD COLUMN IF NOT EXISTS op_visit_id INTEGER,
    ADD COLUMN IF NOT EXISTS ip_admission_id INTEGER;

ALTER TABLE invoices
    ALTER COLUMN admission_date DROP NOT NULL,
    ALTER COLUMN discharge_date DROP NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_invoices_patient'
          AND conrelid = 'public.invoices'::regclass
    ) THEN
        ALTER TABLE invoices
            ADD CONSTRAINT fk_invoices_patient
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_invoices_op_visit'
          AND conrelid = 'public.invoices'::regclass
    ) THEN
        ALTER TABLE invoices
            ADD CONSTRAINT fk_invoices_op_visit
            FOREIGN KEY (op_visit_id) REFERENCES op_visits(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_invoices_ip_admission'
          AND conrelid = 'public.invoices'::regclass
    ) THEN
        ALTER TABLE invoices
            ADD CONSTRAINT fk_invoices_ip_admission
            FOREIGN KEY (ip_admission_id) REFERENCES ip_admissions(id) ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_invoice_billing_encounter'
          AND conrelid = 'public.invoices'::regclass
    ) THEN
        ALTER TABLE invoices
            ADD CONSTRAINT ck_invoice_billing_encounter CHECK (
                (billing_type IS NULL AND op_visit_id IS NULL AND ip_admission_id IS NULL)
                OR (billing_type = 'OP' AND op_visit_id IS NOT NULL AND ip_admission_id IS NULL)
                OR (billing_type = 'IP' AND ip_admission_id IS NOT NULL AND op_visit_id IS NULL)
            );
    END IF;
END $$;

-- These unique indexes enforce one invoice per encounter and leave multiple NULLs valid.
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_op_visit_id ON invoices(op_visit_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_ip_admission_id ON invoices(ip_admission_id);
CREATE INDEX IF NOT EXISTS ix_invoices_op_visit_id ON invoices(op_visit_id);
CREATE INDEX IF NOT EXISTS ix_invoices_ip_admission_id ON invoices(ip_admission_id);

-- Unique bill number constraint/index.
CREATE UNIQUE INDEX IF NOT EXISTS uq_invoices_bill_no ON invoices(bill_no);

-- Annual OP/IP counters. Stop if an existing object has an incompatible shape.
DO $$
DECLARE
    counter_columns text[];
BEGIN
    IF to_regclass('public.encounter_number_counters') IS NOT NULL THEN
        SELECT array_agg(column_name ORDER BY column_name)
        INTO counter_columns
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'encounter_number_counters';
        IF NOT ('encounter_type' = ANY(counter_columns)
                AND 'business_year' = ANY(counter_columns)
                AND 'last_number' = ANY(counter_columns)) THEN
            RAISE EXCEPTION 'Conflict: encounter_number_counters lacks business_year/required columns';
        END IF;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS encounter_number_counters (
    encounter_type VARCHAR(2) NOT NULL,
    business_year INTEGER NOT NULL,
    last_number BIGINT NOT NULL,
    PRIMARY KEY (encounter_type, business_year),
    CHECK (encounter_type IN ('OP', 'IP'))
);

-- Numeric MRD continuity: existing code starts at 22001 when no row exists.
CREATE SEQUENCE IF NOT EXISTS patient_mrd_seq;
DO $$
DECLARE
    max_mrd BIGINT;
BEGIN
    SELECT COALESCE(MAX(mrd_number::bigint), 22000)
    INTO max_mrd
    FROM patients;

    PERFORM setval('patient_mrd_seq', max_mrd, true);
END $$;

-- Continuous global bill sequence, initialized above the maximum numeric suffix.
CREATE SEQUENCE IF NOT EXISTS invoice_bill_seq;
DO $$
DECLARE
    max_bill BIGINT;
BEGIN
    SELECT COALESCE(MAX((regexp_match(bill_no, '([0-9]+)$'))[1]::bigint), 0)
    INTO max_bill
    FROM invoices
    WHERE bill_no IS NOT NULL AND bill_no ~ '[0-9]+$';

    IF max_bill > 0 THEN
        PERFORM setval('invoice_bill_seq', max_bill, true);
    ELSE
        PERFORM setval('invoice_bill_seq', 1, false);
    END IF;
END $$;

COMMIT;

-- Post-migration verification:
-- SELECT count(*) FROM invoices i LEFT JOIN patients p ON p.id=i.patient_id WHERE i.patient_id IS NOT NULL AND p.id IS NULL;
-- SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE conname IN ('fk_invoices_patient','fk_invoices_op_visit','fk_invoices_ip_admission','ck_invoice_billing_encounter');
-- SELECT indexname, indexdef FROM pg_indexes WHERE tablename='invoices' AND indexname IN ('uq_invoices_bill_no','uq_invoices_op_visit_id','uq_invoices_ip_admission_id');
-- SELECT sequence_name FROM information_schema.sequences WHERE sequence_name IN ('patient_mrd_seq','invoice_bill_seq');
-- SELECT * FROM encounter_number_counters ORDER BY encounter_type, business_year;
