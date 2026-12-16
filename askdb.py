from llm import ask_llm
from google.genai import types

#these to connect llm to postgresql
import os 
import psycopg
from dotenv import load_dotenv

#import pydanctic to format the gemini answers 
from pydantic import BaseModel

class SQLAnswer(BaseModel):
    sql: str
    explanation: str #one plain-English line, like "Sums balances of savings accounts per region". Analysts can check it means what they asked.


SCHEMA = """ Table customers: one row per customer
 customer_id (int): a id number given to each customer, different for each customer 
    segment (text): one of 'premium','business', 'retail'
    region (text): one of 'East', 'West', 'North', 'South'

    Table accounts: one row per account
    account_id (int): a id for each account, distinct
    customer_id (int): links to customers.customer_id
    account_type (text): one of 'savings', 'current'
    status (text): one of 'active', 'closed', 'frozen'
    opened_date (date): can not be null, when the account was created 
    balance (numeric): the balance left in the account, upto 2 decimal numbers

     Table merchants: one row per shop that accepts payments
    merchant_id (int): unique id for each merchant
    merchant_name (text): name of the shop
    category (text): one of 'grocery', 'electronics', 'fashion', 'travel', 'food'
    city (text): one of 'Mumbai', 'Pune', 'Delhi', 'Bengaluru', 'Chennai'
    onboarded_date (date): when the merchant joined

    Table transactions: one row per card/UPI payment from an account to a merchant
    transaction_id (int): unique id for each payment
    account_id (int): links to accounts.account_id (who paid)
    merchant_id (int): links to merchants.merchant_id (who was paid)
    amount (numeric): payment amount, always above 0
    channel (text): one of 'upi', 'card', 'netbanking', 'wallet'
    status (text): one of 'success', 'failed', 'pending'
    created_at (timestamp): when the payment was made

    Table transfers: one row per money transfer between two accounts
    transfer_id (int): unique id for each transfer
    from_account_id (int): links to accounts.account_id (sender)
    to_account_id (int): links to accounts.account_id (receiver), never the same as sender
    amount (numeric): amount moved
    status (text): one of 'success', 'failed', 'pending'
    created_at (timestamp): when the transfer was made

    Table refunds: one row per refund of a successful transaction
    refund_id (int): unique id for each refund
    transaction_id (int): links to transactions.transaction_id
    amount (numeric): amount refunded
    status (text): one of 'completed', 'processing', 'rejected'
    requested_at (timestamp): when the customer asked for the refund
    completed_at (timestamp): when the money was returned; NULL if not completed
    """


RULES = """ You write SQL for a bank company's analysts.
rules:
- Write PostgreSQL only.
- Reply with exactly one SELECT statement and nothing else: put only the SQL in sql no markdown.
- Always name the columns. Never use SELECT *
- Use only the tables and columns listed below.
- If the question cannot be answered with these tables, reply exactly: CANNOT_ANSWER
- 'Revenue' - SUM(amount) from transactions where status = 'success'
- Data cover 2022 to 2025  For "this month" or "last month", use the latest month in the data.

Tables:
"""

EXAMPLES = """
Examples:
Q: revenue per merchant category
SQL: SELECT m.category, SUM(t.amount) AS revenue FROM transactions t JOIN merchants m ON t.merchant_id = m.merchant_id WHERE t.status = 'success' GROUP BY m.category ORDER BY revenue DESC

Q: failed transactions per channel
SQL: SELECT t.channel, COUNT(t.transaction_id) AS failed_transactions FROM transactions t WHERE t.status = 'failed' GROUP BY t.channel ORDER BY failed_transactions DESC

Q: how many refunds were requested in 2025
SQL: SELECT COUNT(r.refund_id) AS refunds_requested FROM refunds r WHERE r.requested_at >= '2025-01-01' AND r.requested_at < '2026-01-01'
"""

SYSTEM = RULES + SCHEMA + EXAMPLES

history = [] #history list

#makes the conection
load_dotenv()
conn = psycopg.connect(host="localhost", port=5433, dbname="fintech", user="askdb_reader", password=os.getenv("READER_PASSWORD")) #opens a connection. port = 5433- docker postgres and password from .env

cur=conn.cursor() #creates an SQL sender

def log_query(question, sql, outcome):  # a function with 3 inputs
    cur.execute(
        "INSERT INTO audit_log (question, generated_sql, outcome) VALUES (%s, %s, %s);",  # 3 columns, 3 slots
        (question, sql, outcome),  # values in the same order as the columns
    )
    conn.commit()  # saves the row; without this the log line is lost


while True:
    user_text = input("You: ") #users query
    if user_text.strip().lower() in ("quit", "exit"):
        break #breaks/stops when user enters quit or exit
    history.append(types.Content(role="user", parts=[types.Part(text=user_text)])) #appends the users texts into the history
    answer = ask_llm(history, system=SYSTEM, temperature=0, schema=SQLAnswer) #calling the function ask_llm from llm.py
    history.append(types.Content(role="model", parts=[types.Part(text=answer.sql)])) #appends AI reply to the history (above the if, so it runs every round)

    if answer.sql.strip() == "CANNOT_ANSWER": #not a query: CANNOT_ANSWER is a signal for the code, never shown to the user
        print("AI:", answer.explanation) #tells the user why it can't answer
        log_query(user_text, None, "cannot_answer")
        continue #skips the rest and asks for the next question

    print("AI:", answer.sql)#prints AI reply - only the sql part
    print("AI:", answer.explanation)#prints AI reply - only the explantion part
    cur.execute(answer.sql) #runs the SQL as askdb_reader
    rows = cur.fetchall() #gets all result rows as a list of tuples
    log_query(user_text, answer.sql, "ok") 
    for r in rows:
        print(r) #prints one row per line
    
