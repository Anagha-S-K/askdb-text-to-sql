# AskDB: a text-to-SQL data analyst agent (in progress)

Ask a question in plain English and get an answer from a PostgreSQL database.
The data belongs to a fictional fintech company and is entirely synthetic.

```
You: revenue by region
AI: SELECT c.region, SUM(t.amount) AS revenue FROM transactions t JOIN accounts a ON t.account_id = a.account_id JOIN customers c ON a.customer_id = c.customer_id WHERE t.status = 'success' GROUP BY c.region ORDER BY revenue DESC
AI: Calculates total revenue (sum of successful transactions amount) grouped by customer region.
('North', Decimal('1312810.00'))
('West', Decimal('1097566.00'))
...
You: hows the weather today?
AI: The question cannot be answered using the provided database schema and tables as it is unrelated to banking data.
```

## How it works
1. The question goes to Gemini together with a description of the tables (only the columns the AI may read), business rules (for example, "revenue" means successful payments only) and a few example question/SQL pairs.
2. Gemini replies in a fixed structure (Pydantic): the SQL plus a one-line explanation of how it read the question.
3. If the question can't be answered from the data, Gemini returns `CANNOT_ANSWER` and the user sees the reason instead of a query.
4. Otherwise the SQL runs on a **read-only database role** and the rows are printed.
5. The conversation keeps a short memory, so follow-ups such as "now only for savings accounts" work.

## Safety
- The AI connects as `askdb_reader`, a role that can only `SELECT`. `INSERT`, `DELETE` and `DROP` are refused by Postgres itself, even if the model is tricked into writing them.
- Personal columns (customer name, email, account number) are not granted to that role and are left out of the prompt, so the model never sees or queries them.
- API keys and passwords live in `.env`, which is never committed.

## Done so far
- Six-table PostgreSQL schema (customers, accounts, merchants, transactions, transfers, refunds)
- Synthetic data generator with a fixed seed, so results are repeatable
- Gemini API client with timeouts and retries with exponential backoff
- Read-only role with column-level permissions (`roles.sql`)
- Text-to-SQL with schema in the prompt, business rules, few-shot examples and structured output

## Planned
Masking views, row-level security and an audit log; SQL validation and row limits with tests; self-correction on SQL errors; schema retrieval with embeddings; FastAPI backend and a web page; evaluation set.

## Tech
Python, PostgreSQL (Docker), Gemini API, psycopg, Pydantic, Faker

## Setup
1. Create a virtual environment and run `pip install -r requirements.txt`
2. Create a `.env` file with `GEMINI_API_KEY`, `MODEL_NAME`, `POSTGRES_PASSWORD` and `READER_PASSWORD`
3. Start Postgres:
   `docker run --name askdb-pg -e POSTGRES_PASSWORD=<password> -p 5433:5432 -d pgvector/pgvector:pg16`
4. Create the database and tables:
   `docker exec askdb-pg createdb -U postgres fintech`
   `docker cp schema.sql askdb-pg:/tmp/schema.sql`
   `docker exec askdb-pg psql -U postgres -d fintech -f /tmp/schema.sql`
5. Load the data: `python generate_data.py` (this empties the tables first)
6. Create the read-only role: replace `Change_me` in `roles.sql` with your `READER_PASSWORD`, then run it the same way as `schema.sql`
7. Ask questions: `python askdb.py` (type `exit` to quit)
