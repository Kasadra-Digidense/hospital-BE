# Database Migration: Patient OP/IP Billing

## Scope
Use `002_op_ip_billing.sql` as the deployment migration. It creates OP/IP encounter tables, adds invoice encounter columns and restrictive foreign keys, makes invoice dates nullable, adds the legacy-compatible encounter check, and initializes numbering state.

Migration `001_patient_op_ip_invoice_numbering.sql` is an earlier draft and must not be used for deployment.

## Required pre-deployment checks
1. Back up PostgreSQL and record current sequence/bill/encounter values.
2. Controlled write access or a maintenance window is required for table alterations and indexes.
3. Verify `patients`, `doctors`, `invoices`, and all invoice child tables exist.
4. Verify no duplicate `invoices.bill_no` values exist.
5. Verify every non-null `invoices.patient_id` exists in `patients`.
6. Verify existing `patients.mrd_number` values are numeric.
7. Verify `op_visits` and `ip_admissions` are absent or already match the required shape.
8. Confirm existing invoice date values do not need rewriting.

## Execution order
Run the migration once after review:

```sql
\i database/migrations/002_op_ip_billing.sql
```

Use the verification queries at the end of the migration before application deployment.

## Lock and downtime considerations
Adding foreign keys and unique indexes can take locks or require table scans. Review on a production copy, then execute during controlled write access. No table is recreated and no existing row is deleted or rewritten.

## Rollback
`002_op_ip_billing.rollback.sql` removes only the counter table and numbering sequences. It does not remove encounter tables, invoice columns, constraints, indexes, or records.

After migration 002 has accepted new encounters or invoices, rollback of numbering objects can permit number reuse and must not be considered a complete rollback. Run the rollback only for an explicitly approved pre-production rollback.

## Deployment assumptions
- OP/IP numbers reset annually by Asia/Kolkata business year and are shared globally.
- Bill numbering is continuous and sequence gaps after failures are accepted.
- Existing numeric MRDs remain numeric and continue without annual reset.
- Legacy IP values in `patients.ip_number` remain untouched.
