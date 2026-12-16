-- creating a role 
create role askdb_reader login password 'Change_me';

--grant tables with no personal info
GRANT SELECT ON merchants, transactions, transfers, refunds TO askdb_reader;

--grant column level access
grant select (account_id, balance, customer_id, account_type, opened_date, status) on accounts to askdb_reader;
grant select (customer_id, region, segment) on customers to askdb_reader;

---creating a masked view of customers with masked email
create view customers_masked as 
select customer_id, segment, region,left(email, 1) || '***@' || split_part(email, '@', 2) as masked_email from customers c;

---granting access to this masked view
grant select on customers_masked to askdb_reader;

-- Row-level security on customers: with RLS on and no policy, nobody but the owner sees any rows
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;

-- The AI's role may see every customer row
CREATE POLICY askdb ON customers
    FOR SELECT TO askdb_reader
    USING (true);

-- Example of a per-region analyst: can log in nowhere, only reads safe columns
CREATE ROLE north_analyst;
GRANT SELECT (customer_id, segment, region) ON customers TO north_analyst;

-- ...and sees only North customers
CREATE POLICY north_only ON customers
    FOR SELECT TO north_analyst
    USING (region = 'North');



-- Audit log: one row per question the AI handled (who asked what, what SQL ran, what happened)
CREATE TABLE audit_log (
    audit_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asked_at timestamp NOT NULL DEFAULT now(),
    question text NOT NULL,
    generated_sql text,
    outcome text NOT NULL
);

-- INSERT only: the AI can add log lines but never edit or erase them, so it can't cover its tracks
GRANT INSERT ON audit_log TO askdb_reader;