-- Read-only production verification. Run against the intended database with a
-- role permitted to read the public schema. No sequence values are advanced.
-- Guarded data probes use PostgreSQL's query_to_xml with SELECT-only query text
-- so absent relations or columns are reported as SKIPPED instead of failing.

-- 1. Connection and schema identity
SELECT current_database() AS database_name,
       current_user AS current_user,
       version() AS postgresql_version,
       current_schema() AS current_schema,  
       current_schemas(true) AS effective_schemas,
       current_setting('search_path') AS search_path;

-- 2. Required and related table existence in public
SELECT expected.table_name,
       to_regclass(format('public.%I', expected.table_name)) IS NOT NULL AS exists_in_public
FROM (VALUES
    ('patients'),
    ('doctors'),
    ('invoices'),
    ('op_visits'),
    ('ip_admissions'),
    ('encounter_number_counters'),
    ('invoice_room_charges'),
    ('invoice_treatment_charges'),
    ('invoice_additional_charges'),
    ('invoice_payments'),
    ('rooms'),
    ('treatments')
) AS expected(table_name)
ORDER BY expected.table_name;

-- 3. Columns, types, nullability, and defaults for relevant public tables
SELECT table_name,
       ordinal_position,
       column_name,
       data_type,
       udt_name,
       is_nullable,
       column_default
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN (
      'patients', 'doctors', 'invoices', 'op_visits', 'ip_admissions',
      'encounter_number_counters', 'invoice_room_charges',
      'invoice_treatment_charges', 'invoice_additional_charges',
      'invoice_payments', 'rooms', 'treatments'
  )
ORDER BY table_name, ordinal_position;

-- 4. Primary keys and unique constraints
SELECT tbl.relname AS table_name,
       con.conname AS constraint_name,
       CASE con.contype WHEN 'p' THEN 'PRIMARY KEY' WHEN 'u' THEN 'UNIQUE' END AS constraint_type,
       pg_get_constraintdef(con.oid, true) AS definition
FROM pg_catalog.pg_constraint AS con
JOIN pg_catalog.pg_class AS tbl ON tbl.oid = con.conrelid
JOIN pg_catalog.pg_namespace AS ns ON ns.oid = tbl.relnamespace
WHERE ns.nspname = 'public'
  AND con.contype IN ('p', 'u')
  AND tbl.relname IN (
      'patients', 'doctors', 'invoices', 'op_visits', 'ip_admissions',
      'encounter_number_counters', 'invoice_room_charges',
      'invoice_treatment_charges', 'invoice_additional_charges',
      'invoice_payments', 'rooms', 'treatments'
  )
ORDER BY tbl.relname, constraint_type, con.conname;

-- 5. Foreign keys, referenced tables, and ON DELETE behavior
SELECT source.relname AS table_name,
       con.conname AS constraint_name,
       pg_get_constraintdef(con.oid, true) AS definition,
       target_ns.nspname AS referenced_schema,
       target.relname AS referenced_table,
       CASE con.confdeltype
           WHEN 'a' THEN 'NO ACTION'
           WHEN 'r' THEN 'RESTRICT'
           WHEN 'c' THEN 'CASCADE'
           WHEN 'n' THEN 'SET NULL'
           WHEN 'd' THEN 'SET DEFAULT'
       END AS on_delete
FROM pg_catalog.pg_constraint AS con
JOIN pg_catalog.pg_class AS source ON source.oid = con.conrelid
JOIN pg_catalog.pg_namespace AS source_ns ON source_ns.oid = source.relnamespace
JOIN pg_catalog.pg_class AS target ON target.oid = con.confrelid
JOIN pg_catalog.pg_namespace AS target_ns ON target_ns.oid = target.relnamespace
WHERE source_ns.nspname = 'public'
  AND con.contype = 'f'
  AND source.relname IN (
      'patients', 'doctors', 'invoices', 'op_visits', 'ip_admissions',
      'encounter_number_counters', 'invoice_room_charges',
      'invoice_treatment_charges', 'invoice_additional_charges',
      'invoice_payments', 'rooms', 'treatments'
  )
ORDER BY source.relname, con.conname;

-- 6. Existing indexes and definitions
SELECT schemaname, tablename, indexname, indexdef
FROM pg_catalog.pg_indexes
WHERE schemaname = 'public'
  AND tablename IN (
      'patients', 'doctors', 'invoices', 'op_visits', 'ip_admissions',
      'encounter_number_counters', 'invoice_room_charges',
      'invoice_treatment_charges', 'invoice_additional_charges',
      'invoice_payments', 'rooms', 'treatments'
  )
ORDER BY tablename, indexname;

-- 7. Check constraints and definitions
SELECT tbl.relname AS table_name,
       con.conname AS constraint_name,
       pg_get_constraintdef(con.oid, true) AS definition,
       con.convalidated AS is_validated
FROM pg_catalog.pg_constraint AS con
JOIN pg_catalog.pg_class AS tbl ON tbl.oid = con.conrelid
JOIN pg_catalog.pg_namespace AS ns ON ns.oid = tbl.relnamespace
WHERE ns.nspname = 'public'
  AND con.contype = 'c'
  AND tbl.relname IN (
      'patients', 'doctors', 'invoices', 'op_visits', 'ip_admissions',
      'encounter_number_counters', 'invoice_room_charges',
      'invoice_treatment_charges', 'invoice_additional_charges',
      'invoice_payments', 'rooms', 'treatments'
  )
ORDER BY tbl.relname, con.conname;

-- 8. Public sequence settings and ownership. last_value is observational only
-- and may be NULL when the role cannot read sequence state.
SELECT seq.schemaname,
       seq.sequencename,
       seq.data_type,
       seq.start_value,
       seq.min_value,
       seq.max_value,
       seq.increment_by,
       seq.cycle,
       seq.cache_size,
       seq.last_value,
       owner_ns.nspname AS owner_table_schema,
       owner_table.relname AS owner_table,
       owner_attr.attname AS owner_column,
       dep.deptype AS ownership_dependency_type
FROM pg_catalog.pg_sequences AS seq
LEFT JOIN pg_catalog.pg_class AS sequence_class
       ON sequence_class.relname = seq.sequencename
LEFT JOIN pg_catalog.pg_namespace AS sequence_ns
       ON sequence_ns.oid = sequence_class.relnamespace
      AND sequence_ns.nspname = seq.schemaname
LEFT JOIN pg_catalog.pg_depend AS dep
       ON dep.objid = sequence_class.oid
      AND dep.classid = 'pg_class'::regclass
      AND dep.refclassid = 'pg_class'::regclass
      AND dep.deptype IN ('a', 'i')
LEFT JOIN pg_catalog.pg_class AS owner_table ON owner_table.oid = dep.refobjid
LEFT JOIN pg_catalog.pg_namespace AS owner_ns ON owner_ns.oid = owner_table.relnamespace
LEFT JOIN pg_catalog.pg_attribute AS owner_attr
       ON owner_attr.attrelid = owner_table.oid
      AND owner_attr.attnum = dep.refobjsubid
WHERE seq.schemaname = 'public'
ORDER BY seq.sequencename;

-- 9. Existing MRD values: sample, format counts, and maximum numeric suffix.
-- Numeric-only and prefixed/trailing-numeric formats are classified separately.
SELECT CASE
         WHEN to_regclass('public.patients') IS NULL
           OR NOT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public' AND table_name = 'patients'
                 AND column_name = 'mrd_number'
           )
         THEN 'SKIPPED: public.patients.mrd_number is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT (SELECT jsonb_agg(sample_row ORDER BY sample_row->>''mrd_number'') '
             || 'FROM (SELECT jsonb_build_object(''mrd_number'', mrd_number) AS sample_row '
             || 'FROM public.patients ORDER BY mrd_number::text NULLS FIRST LIMIT 25) AS samples) AS sample_values, '
             || '(SELECT jsonb_agg(jsonb_build_object(''format'', format_name, ''row_count'', row_count) '
             || 'ORDER BY format_name) FROM (SELECT CASE '
             || 'WHEN mrd_number::text ~ ''^[0-9]+$'' THEN ''numeric-only'' '
             || 'WHEN mrd_number::text ~ ''^[^0-9]+[0-9]+$'' THEN ''prefixed-with-numeric-suffix'' '
             || 'WHEN mrd_number::text ~ ''[0-9]+$'' THEN ''other-format-with-numeric-suffix'' '
             || 'ELSE ''no-numeric-suffix'' END AS format_name, COUNT(*) AS row_count '
             || 'FROM public.patients GROUP BY 1) AS formats) AS format_counts, '
             || '(SELECT MAX(substring(mrd_number::text FROM ''([0-9]+)$'')::numeric) '
             || 'FROM public.patients WHERE mrd_number::text ~ ''[0-9]+$'') AS highest_numeric_suffix',
             false, true, ''
         ) AS text)
       END AS mrd_analysis;

-- 10. Existing bill numbers: format counts, highest trailing numeric suffix,
-- duplicate values, and values without a trailing numeric suffix.
SELECT CASE
         WHEN to_regclass('public.invoices') IS NULL
           OR NOT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public' AND table_name = 'invoices'
                 AND column_name = 'bill_no'
           )
         THEN 'SKIPPED: public.invoices.bill_no is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT (SELECT jsonb_agg(jsonb_build_object(''format'', format_name, ''row_count'', row_count) '
             || 'ORDER BY format_name) FROM (SELECT CASE '
             || 'WHEN bill_no::text ~ ''^[0-9]+$'' THEN ''numeric-only'' '
             || 'WHEN bill_no::text ~ ''^[^0-9]+[0-9]+$'' THEN ''prefixed-with-numeric-suffix'' '
             || 'WHEN bill_no::text ~ ''[0-9]+$'' THEN ''other-format-with-numeric-suffix'' '
             || 'ELSE ''no-numeric-suffix'' END AS format_name, COUNT(*) AS row_count '
             || 'FROM public.invoices WHERE bill_no IS NOT NULL GROUP BY 1) AS formats) AS format_counts, '
             || '(SELECT MAX(substring(bill_no::text FROM ''([0-9]+)$'')::numeric) '
             || 'FROM public.invoices WHERE bill_no::text ~ ''[0-9]+$'') AS highest_numeric_suffix, '
             || '(SELECT jsonb_agg(jsonb_build_object(''bill_no'', bill_no, ''row_count'', row_count) '
             || 'ORDER BY bill_no) FROM (SELECT bill_no::text AS bill_no, COUNT(*) AS row_count '
             || 'FROM public.invoices WHERE bill_no IS NOT NULL GROUP BY bill_no HAVING COUNT(*) > 1) AS duplicates) '
             || 'AS duplicate_bill_numbers, '
             || '(SELECT jsonb_agg(bill_no::text ORDER BY bill_no::text) FROM public.invoices '
             || 'WHERE bill_no IS NOT NULL AND bill_no::text !~ ''[0-9]+$'') AS nonstandard_values',
             false, true, ''
         ) AS text)
       END AS bill_number_analysis;

-- 11. OP numbers: standard/other format counts, highest valid number per year,
-- duplicate values, and invalid formats. Standard form: OP-YYYY-NNNNNN.
SELECT CASE
         WHEN to_regclass('public.op_visits') IS NULL
           OR NOT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public' AND table_name = 'op_visits'
                 AND column_name = 'op_number'
           )
         THEN 'SKIPPED: public.op_visits.op_number is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT (SELECT jsonb_agg(jsonb_build_object(''format'', format_name, ''row_count'', row_count) '
             || 'ORDER BY format_name) FROM (SELECT CASE WHEN op_number::text ~ ''^OP-[0-9]{4}-[0-9]{6}$'' '
             || 'THEN ''standard OP-YYYY-NNNNNN'' ELSE ''non-standard'' END AS format_name, COUNT(*) AS row_count '
             || 'FROM public.op_visits GROUP BY 1) AS formats) AS format_counts, '
             || '(SELECT jsonb_agg(jsonb_build_object(''year'', year_value, ''highest_number'', highest_number) '
             || 'ORDER BY year_value) FROM (SELECT substring(op_number::text FROM ''^OP-([0-9]{4})-'') AS year_value, '
             || 'MAX(substring(op_number::text FROM ''^OP-[0-9]{4}-([0-9]{6})$'')::numeric) AS highest_number '
             || 'FROM public.op_visits WHERE op_number::text ~ ''^OP-[0-9]{4}-[0-9]{6}$'' '
             || 'GROUP BY 1) AS yearly_maxima) AS highest_valid_by_year, '
             || '(SELECT jsonb_agg(jsonb_build_object(''op_number'', op_number, ''row_count'', row_count) '
             || 'ORDER BY op_number) FROM (SELECT op_number::text AS op_number, COUNT(*) AS row_count '
             || 'FROM public.op_visits GROUP BY op_number HAVING COUNT(*) > 1) AS duplicates) AS duplicates, '
             || '(SELECT jsonb_agg(op_number::text ORDER BY op_number::text) FROM public.op_visits '
             || 'WHERE op_number IS NULL OR op_number::text !~ ''^OP-[0-9]{4}-[0-9]{6}$'') AS invalid_values',
             false, true, ''
         ) AS text)
       END AS op_number_analysis;

-- 12. IP numbers: standard/other format counts, highest valid number per year,
-- duplicate values, and invalid formats. Standard form: IP-YYYY-NNNNNN.
SELECT CASE
         WHEN to_regclass('public.ip_admissions') IS NULL
           OR NOT EXISTS (
               SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public' AND table_name = 'ip_admissions'
                 AND column_name = 'ip_number'
           )
         THEN 'SKIPPED: public.ip_admissions.ip_number is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT (SELECT jsonb_agg(jsonb_build_object(''format'', format_name, ''row_count'', row_count) '
             || 'ORDER BY format_name) FROM (SELECT CASE WHEN ip_number::text ~ ''^IP-[0-9]{4}-[0-9]{6}$'' '
             || 'THEN ''standard IP-YYYY-NNNNNN'' ELSE ''non-standard'' END AS format_name, COUNT(*) AS row_count '
             || 'FROM public.ip_admissions GROUP BY 1) AS formats) AS format_counts, '
             || '(SELECT jsonb_agg(jsonb_build_object(''year'', year_value, ''highest_number'', highest_number) '
             || 'ORDER BY year_value) FROM (SELECT substring(ip_number::text FROM ''^IP-([0-9]{4})-'') AS year_value, '
             || 'MAX(substring(ip_number::text FROM ''^IP-[0-9]{4}-([0-9]{6})$'')::numeric) AS highest_number '
             || 'FROM public.ip_admissions WHERE ip_number::text ~ ''^IP-[0-9]{4}-[0-9]{6}$'' '
             || 'GROUP BY 1) AS yearly_maxima) AS highest_valid_by_year, '
             || '(SELECT jsonb_agg(jsonb_build_object(''ip_number'', ip_number, ''row_count'', row_count) '
             || 'ORDER BY ip_number) FROM (SELECT ip_number::text AS ip_number, COUNT(*) AS row_count '
             || 'FROM public.ip_admissions GROUP BY ip_number HAVING COUNT(*) > 1) AS duplicates) AS duplicates, '
             || '(SELECT jsonb_agg(ip_number::text ORDER BY ip_number::text) FROM public.ip_admissions '
             || 'WHERE ip_number IS NULL OR ip_number::text !~ ''^IP-[0-9]{4}-[0-9]{6}$'') AS invalid_values',
             false, true, ''
         ) AS text)
       END AS ip_number_analysis;

-- 13. Encounter counters: identify whether year or business_year is present,
-- show every counter row, and compare with encounter numbers where possible.
SELECT expected.column_name,
     EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public'
         AND table_name = 'encounter_number_counters'
         AND information_schema.columns.column_name = expected.column_name
     ) AS column_exists
FROM (VALUES ('year'), ('business_year')) AS expected(column_name)
ORDER BY expected.column_name;

SELECT CASE
         WHEN to_regclass('public.encounter_number_counters') IS NULL
         THEN 'SKIPPED: public.encounter_number_counters is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
              'SELECT jsonb_agg(to_jsonb(c) ORDER BY to_jsonb(c)::text) AS all_counter_rows '
              || 'FROM public.encounter_number_counters AS c',
             false, true, ''
         ) AS text)
       END AS encounter_counter_analysis;

      SELECT CASE
          WHEN to_regclass('public.encounter_number_counters') IS NULL
            OR to_regclass('public.op_visits') IS NULL
            OR to_regclass('public.ip_admissions') IS NULL
             OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                            AND table_name = 'encounter_number_counters'
                            AND column_name IN ('year', 'business_year'))
            OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                 AND table_name = 'encounter_number_counters' AND column_name = 'encounter_type')
            OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                 AND table_name = 'encounter_number_counters' AND column_name = 'last_number')
            OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                 AND table_name = 'op_visits' AND column_name = 'op_number')
            OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                 AND table_name = 'ip_admissions' AND column_name = 'ip_number')
          THEN 'SKIPPED: comparison requires counter, OP, and IP tables with expected number columns'::text
          ELSE xmlserialize(content pg_catalog.query_to_xml(
              'SELECT c.encounter_type::text AS encounter_type, '
              || 'c.' || CASE
                WHEN EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                   AND table_name = 'encounter_number_counters' AND column_name = 'business_year')
                THEN 'business_year' ELSE 'year' END
              || '::text AS counter_year, c.last_number::text AS counter_last_number, observed.max_number, '
              || 'CASE WHEN c.last_number::text ~ ''^[0-9]+$'' AND observed.max_number IS NOT NULL '
              || 'THEN c.last_number::numeric < observed.max_number ELSE NULL END AS counter_is_behind '
              || 'FROM public.encounter_number_counters AS c '
              || 'JOIN LATERAL (SELECT MAX(parsed.number_value) AS max_number FROM ('
              || 'SELECT substring(op_number::text FROM ''^OP-[0-9]{4}-([0-9]{6})$'')::numeric AS number_value '
              || 'FROM public.op_visits WHERE c.encounter_type::text = ''OP'' '
              || 'AND op_number::text ~ ''^OP-[0-9]{4}-[0-9]{6}$'' '
              || 'AND substring(op_number::text FROM ''^OP-([0-9]{4})-'') = c.' || CASE
                WHEN EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                   AND table_name = 'encounter_number_counters' AND column_name = 'business_year')
                THEN 'business_year' ELSE 'year' END
              || '::text UNION ALL '
              || 'SELECT substring(ip_number::text FROM ''^IP-[0-9]{4}-([0-9]{6})$'')::numeric '
              || 'FROM public.ip_admissions WHERE c.encounter_type::text = ''IP'' '
              || 'AND ip_number::text ~ ''^IP-[0-9]{4}-[0-9]{6}$'' '
              || 'AND substring(ip_number::text FROM ''^IP-([0-9]{4})-'') = c.' || CASE
                WHEN EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                   AND table_name = 'encounter_number_counters' AND column_name = 'business_year')
                THEN 'business_year' ELSE 'year' END
              || '::text) AS parsed) AS observed ON true '
              || 'WHERE c.encounter_type::text IN (''OP'', ''IP'') '
              || 'ORDER BY c.encounter_type::text, counter_year',
              false, true, ''
          ) AS text)
        END AS encounter_counter_comparison;

-- 14. Invoice integrity: duplicate bill numbers, orphan references, invalid
-- billing_type/encounter combinations, and NULLs in required invoice columns.
SELECT CASE
         WHEN to_regclass('public.invoices') IS NULL
         THEN 'SKIPPED: public.invoices is absent'::text
         WHEN NOT (
             (SELECT COUNT(*) = 5 FROM information_schema.columns
              WHERE table_schema = 'public' AND table_name = 'invoices'
                AND column_name IN ('bill_no', 'patient_id', 'billing_type', 'op_visit_id', 'ip_admission_id'))
             AND to_regclass('public.patients') IS NOT NULL
             AND EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                         AND table_name = 'patients' AND column_name = 'id')
             AND to_regclass('public.op_visits') IS NOT NULL
             AND EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                         AND table_name = 'op_visits' AND column_name = 'id')
             AND to_regclass('public.ip_admissions') IS NOT NULL
             AND EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                         AND table_name = 'ip_admissions' AND column_name = 'id')
             AND (SELECT COUNT(*) = 2 FROM information_schema.columns
                  WHERE table_schema = 'public' AND table_name = 'invoices'
                    AND column_name IN ('id', 'consultant'))
         )
         THEN 'SKIPPED: invoice integrity requires invoice fields id/consultant/bill_no/patient_id/billing_type/op_visit_id/ip_admission_id and patient/OP/IP id columns'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT (SELECT jsonb_agg(jsonb_build_object(''bill_no'', bill_no, ''row_count'', row_count) '
             || 'ORDER BY bill_no) FROM (SELECT bill_no::text AS bill_no, COUNT(*) AS row_count '
             || 'FROM public.invoices WHERE bill_no IS NOT NULL GROUP BY bill_no HAVING COUNT(*) > 1) AS d) '
             || 'AS duplicate_bill_numbers, '
             || '(SELECT COUNT(*) FROM public.invoices i LEFT JOIN public.patients p ON p.id = i.patient_id '
             || 'WHERE i.patient_id IS NOT NULL AND p.id IS NULL) AS orphan_patient_reference_count, '
             || '(SELECT COUNT(*) FROM public.invoices i LEFT JOIN public.op_visits o ON o.id = i.op_visit_id '
             || 'WHERE i.op_visit_id IS NOT NULL AND o.id IS NULL) AS orphan_op_reference_count, '
             || '(SELECT COUNT(*) FROM public.invoices i LEFT JOIN public.ip_admissions a ON a.id = i.ip_admission_id '
             || 'WHERE i.ip_admission_id IS NOT NULL AND a.id IS NULL) AS orphan_ip_reference_count, '
             || '(SELECT jsonb_agg(jsonb_build_object(''invoice_id'', id, ''billing_type'', billing_type, '
             || '''op_visit_id'', op_visit_id, ''ip_admission_id'', ip_admission_id) ORDER BY id) '
             || 'FROM public.invoices WHERE NOT COALESCE(((billing_type IS NULL AND op_visit_id IS NULL AND ip_admission_id IS NULL) '
             || 'OR (billing_type = ''OP'' AND op_visit_id IS NOT NULL AND ip_admission_id IS NULL) '
             || 'OR (billing_type = ''IP'' AND ip_admission_id IS NOT NULL AND op_visit_id IS NULL)), false)) '
             || 'AS invalid_billing_encounter_rows, '
             || '(SELECT jsonb_build_object(''patient_id'', COUNT(*) FILTER (WHERE patient_id IS NULL), '
             || '''bill_no'', COUNT(*) FILTER (WHERE bill_no IS NULL), '
             || '''consultant'', CASE WHEN EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = ''public'' '
             || 'AND table_name = ''invoices'' AND column_name = ''consultant'') '
             || 'THEN (SELECT COUNT(*) FROM public.invoices WHERE consultant IS NULL) ELSE NULL END) '
             || 'FROM public.invoices) AS null_required_values',
             false, true, ''
         ) AS text)
       END AS invoice_integrity_analysis;

-- 15. OP/IP patient and doctor foreign-key integrity. Each probe is independently
-- guarded for source/target relations and required columns.
SELECT CASE
         WHEN to_regclass('public.op_visits') IS NULL OR to_regclass('public.patients') IS NULL
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'op_visits' AND column_name = 'patient_id')
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'patients' AND column_name = 'id')
         THEN 'SKIPPED: OP patient-reference check requires op_visits.patient_id and patients.id'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT COUNT(*) AS orphan_op_patient_references FROM public.op_visits o '
             || 'LEFT JOIN public.patients p ON p.id = o.patient_id '
             || 'WHERE o.patient_id IS NOT NULL AND p.id IS NULL', false, true, ''
         ) AS text)
       END AS op_patient_integrity;

SELECT CASE
         WHEN to_regclass('public.op_visits') IS NULL OR to_regclass('public.doctors') IS NULL
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'op_visits' AND column_name = 'doctor_id')
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'doctors' AND column_name = 'id')
         THEN 'SKIPPED: OP doctor-reference check requires op_visits.doctor_id and doctors.id'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT COUNT(*) AS orphan_op_doctor_references FROM public.op_visits o '
             || 'LEFT JOIN public.doctors d ON d.id = o.doctor_id '
             || 'WHERE o.doctor_id IS NOT NULL AND d.id IS NULL', false, true, ''
         ) AS text)
       END AS op_doctor_integrity;

SELECT CASE
         WHEN to_regclass('public.ip_admissions') IS NULL OR to_regclass('public.patients') IS NULL
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'ip_admissions' AND column_name = 'patient_id')
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'patients' AND column_name = 'id')
         THEN 'SKIPPED: IP patient-reference check requires ip_admissions.patient_id and patients.id'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT COUNT(*) AS orphan_ip_patient_references FROM public.ip_admissions i '
             || 'LEFT JOIN public.patients p ON p.id = i.patient_id '
             || 'WHERE i.patient_id IS NOT NULL AND p.id IS NULL', false, true, ''
         ) AS text)
       END AS ip_patient_integrity;

SELECT CASE
         WHEN to_regclass('public.ip_admissions') IS NULL OR to_regclass('public.doctors') IS NULL
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'ip_admissions' AND column_name = 'doctor_id')
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'doctors' AND column_name = 'id')
         THEN 'SKIPPED: IP doctor-reference check requires ip_admissions.doctor_id and doctors.id'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT COUNT(*) AS orphan_ip_doctor_references FROM public.ip_admissions i '
             || 'LEFT JOIN public.doctors d ON d.id = i.doctor_id '
             || 'WHERE i.doctor_id IS NOT NULL AND d.id IS NULL', false, true, ''
         ) AS text)
       END AS ip_doctor_integrity;

-- 16. Legacy patients.ip_number values are reported without assigning meaning
-- to their format or changing them.
SELECT CASE
         WHEN to_regclass('public.patients') IS NULL
           OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
                          AND table_name = 'patients' AND column_name = 'ip_number')
         THEN 'SKIPPED: public.patients.ip_number is absent'::text
         ELSE xmlserialize(content pg_catalog.query_to_xml(
             'SELECT COUNT(*) AS total_patients, '
             || 'COUNT(*) FILTER (WHERE ip_number IS NULL) AS null_ip_number_count, '
             || 'COUNT(*) FILTER (WHERE ip_number IS NOT NULL) AS nonnull_ip_number_count, '
             || '(SELECT jsonb_agg(ip_number::text ORDER BY ip_number::text) '
             || 'FROM (SELECT ip_number FROM public.patients WHERE ip_number IS NOT NULL '
             || 'ORDER BY ip_number::text LIMIT 100) AS sample) AS sample_legacy_values '
             || 'FROM public.patients', false, true, ''
         ) AS text)
       END AS legacy_patient_ip_number_analysis;

-- 17. Required invoice child tables and their FK definitions are covered by the
-- table inventory and FK catalog queries above. This lists each child's current
-- FK status explicitly, including the referenced relation when present.
SELECT required.table_name,
       to_regclass(format('public.%I', required.table_name)) IS NOT NULL AS table_exists,
       con.conname AS foreign_key_name,
       pg_get_constraintdef(con.oid, true) AS foreign_key_definition
FROM (VALUES
    ('invoice_room_charges'),
    ('invoice_treatment_charges'),
    ('invoice_additional_charges'),
    ('invoice_payments')
) AS required(table_name)
LEFT JOIN pg_catalog.pg_class AS tbl ON tbl.relname = required.table_name
                    AND tbl.relnamespace = (SELECT oid FROM pg_catalog.pg_namespace WHERE nspname = 'public')
LEFT JOIN pg_catalog.pg_constraint AS con ON con.conrelid = tbl.oid AND con.contype = 'f'
ORDER BY required.table_name, con.conname;