# AskDB: a text-to-SQL data analyst agent (in progress)

Ask a question in plain English and get an answer from a PostgreSQL database.
The data is a fictional fintech company's, and it is entirely synthetic.

## Done so far
- Six-table PostgreSQL schema (customers, accounts, merchants, transactions, transfers, refunds)
- Synthetic data generator with a fixed seed, so results are repeatable
- Gemini API client with timeouts and retries with exponential backoff
- Early prototype that turns a question into a SQL query (it does not run it yet)

## Planned
Read-only database user, SQL validation, running the generated queries, evaluation set, API.

## Tech
Python, PostgreSQL (Docker), Gemini API, psycopg, Faker

## Setup
1. Create a virtual environment and run `pip install -r requirements.txt`
2. Create a `.env` file with `GEMINI_API_KEY`, `MODEL_NAME` and `POSTGRES_PASSWORD`
3. Start Postgres:
   `docker run --name askdb-pg -e POSTGRES_PASSWORD=<password> -p 5433:5432 -d pgvector/pgvector:pg16`
4. Create the database and tables:
   `docker exec askdb-pg createdb -U postgres fintech`
   `docker cp schema.sql askdb-pg:/tmp/schema.sql`
   `docker exec askdb-pg psql -U postgres -d fintech -f /tmp/schema.sql`
5. Load the data: `python generate_data.py` (this empties the tables first)