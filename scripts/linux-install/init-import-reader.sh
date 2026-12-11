#!/bin/sh
set -eu

# The stock image runs this once, as the database owner. Only that owner loads
# source data. Accounts Manager connects through the separate reader role.
PORTFOLIO_READER_PASSWORD=$(cat /run/secrets/accounts_manager_import_password)
export PORTFOLIO_READER_PASSWORD
psql -X --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 <<'SQL'
\getenv reader_password PORTFOLIO_READER_PASSWORD
BEGIN;
CREATE ROLE portfolio_reader LOGIN PASSWORD :'reader_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO portfolio_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO portfolio_reader;
ALTER ROLE portfolio_reader SET default_transaction_read_only = on;
COMMIT;
SQL
