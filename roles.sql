-- creating a role 
create role askdb_reader login password 'Change_me';

--grant tables with no personal info
GRANT SELECT ON merchants, transactions, transfers, refunds TO askdb_reader;

--grant column level access
grant select (account_id, balance, customer_id, account_type, opened_date, status) on accounts to askdb_reader;
grant select (customer_id, region, segment) on customers to askdb_reader;