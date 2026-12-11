from faker import Faker #from faker library brings in Faker tool
Faker.seed(42) #sets the starting number of the random formula
from datetime import date #for random dates 
from datetime import date, datetime, time, timedelta  # date = a day, datetime = day + clock time, time() = midnight, timedelta = a length of time

import os #lets python reads settings
import psycopg #library that talks to postgresql - db
from dotenv import load_dotenv

load_dotenv()

fake=Faker() #Faker=an object and fake is a variable
#print(fake.name()) #generates random name
#print(fake.email()) #generates random email id
#fake email and name are different calls so they dont appear to belong to the same person (Scott Harper pkline@example.org - 1st run)

#name = fake.name() #names can have titles like Dr. Mr. etc
'''first_name = fake.first_name()
last_name = fake.last_name()
name=  first_name + " " +last_name
ename = name.lower().replace(" ", ".")
mail = "@example.com"
email = ename + mail
combine= name +" "+email
#print(name, email)'''
#for loop

customers = [] #create an empty list

for i in range(50):
    #Faker.seed(42) if the seed is inside the loop then the same name will be printed for 5 times
    first_name = fake.first_name()
    last_name = fake.last_name()
    region=fake.random_element(["East", "West", "North", "South"])
    segment=fake.random_element(["premium", "business", "retail"])
    signup_date=fake.date_between(start_date=date(2022, 1, 1), end_date=date(2025, 12, 31))
    name=  first_name + " " +last_name
    ename = name.lower().replace(" ", ".")
    mail = "@example.com"
    email = ename + mail
    customer={
        "full_name": name,
        "email": email,
        "region": region,
        "segment": segment,
        "signup_date": signup_date
    }
    customers.append(customer)
print(len(customers))
print(customers[0])
conn = psycopg.connect(host="localhost", port=5433, dbname="fintech", user="postgres", password=os.getenv("POSTGRES_PASSWORD")) #opens a connection. port = 5433- docker postgres and password from .env

cur=conn.cursor() #creates an SQL sender
cur.execute("TRUNCATE customers, merchants RESTART IDENTITY CASCADE;")  # empty everything, restart IDs at 1
for c in customers:
    cur.execute("INSERT INTO customers (full_name, email, segment, region, signup_date) VALUES (%s, %s, %s, %s, %s);",
    (c["full_name"], c["email"], c["segment"], c["region"], c["signup_date"]),)
cur.execute("Select count(*) from customers;") #runs the SQL
cur.execute("SELECT customer_id FROM customers ORDER BY customer_id;")
rows = cur.fetchall()

customer_ids = []
for row in rows:
    customer_ids.append(row[0])

'''print(customer_ids[:5])
conn.commit()
#print(cur.fetchone()) #gets one result row

conn.close() #hangs up'''


#creating accounts table

cur.execute("SELECT customer_id, signup_date FROM customers ORDER BY customer_id;")  # ask for each customer's ID and signup date
customer_rows = cur.fetchall()  # read all rows: a list of (id, signup_date) pairs

accounts = []  # empty list to hold the accounts
for n in range(1, 71):  # repeat 70 times, n = 1 to 70
    customer_id, signup_date = fake.random_element(customer_rows)  # pick one real customer and split the pair into two variables
    account = {  # one account = one dictionary
        "customer_id": customer_id,  # foreign key: who owns this account
        "account_number": f"AC{n:04d}",  # AC0001, AC0002 ... unique because n never repeats
        "account_type": fake.random_element(["savings", "current"]),  # pick one type
        "status": fake.random_element(["active", "active", "active", "frozen", "closed"]),  # active is listed 3 times, so it is most common
        "opened_date": fake.date_between(start_date=signup_date, end_date=date(2025, 12, 31)),  # never before the customer signed up
        "balance": fake.random_int(min=0, max=200000),  # a whole number of rupees
    }
    accounts.append(account)  # add it to the list

for a in accounts:  # insert one account at a time
    cur.execute("INSERT INTO accounts (customer_id, account_number, account_type, status, opened_date, balance) VALUES (%s, %s, %s, %s, %s, %s);",  # six columns, six slots
    (a["customer_id"], a["account_number"], a["account_type"], a["status"], a["opened_date"], a["balance"]))  # values in the same order

#creating merchant
for n in range(20):  # make 20 shops
    cur.execute("INSERT INTO merchants (merchant_name, category, city, onboarded_date) VALUES (%s, %s, %s, %s);",  # build and insert in one step
    (fake.company(),  # fake business name
     fake.random_element(["grocery", "electronics", "fashion", "travel", "food"]),  # type of shop
     fake.random_element(["Mumbai", "Pune", "Delhi", "Bengaluru", "Chennai"]),  # city
     fake.date_between(start_date=date(2020, 1, 1), end_date=date(2021, 12, 31))))  # joined before any account existed

# creating trancations
cur.execute("SELECT account_id, opened_date FROM accounts ORDER BY account_id;")  # read the account IDs Postgres created
account_rows = cur.fetchall()  # list of (account_id, opened_date)
cur.execute("SELECT merchant_id FROM merchants ORDER BY merchant_id;")  # read the merchant IDs
merchant_ids = [row[0] for row in cur.fetchall()]  # short form of your loop: take the first value of every row

end = datetime(2025, 12, 31, 23, 59)  # last moment any record can be created
for n in range(2000):  # 2000 payments
    account_id, opened_date = fake.random_element(account_rows)  # who paid
    start = datetime.combine(opened_date, time())  # turn the date into a timestamp at midnight
    cur.execute("INSERT INTO transactions (account_id, merchant_id, amount, channel, status, created_at) VALUES (%s, %s, %s, %s, %s, %s);",  # one payment
    (account_id,  # foreign key to accounts
     fake.random_element(merchant_ids),  # foreign key to merchants
     fake.random_int(min=50, max=5000),  # amount, always above 0 (the table checks this)
     fake.random_element(["upi", "card", "netbanking", "wallet"]),  # how they paid
     fake.random_element(["success"] * 8 + ["failed", "pending"]),  # list with success 8 times: about 80% succeed
     fake.date_time_between(start_date=start, end_date=end)))  # after the account was opened

# creating transfers
for n in range(300):  # 300 money transfers
    (from_id, from_opened), (to_id, to_opened) = fake.random_elements(account_rows, length=2, unique=True)  # two DIFFERENT accounts
    start = datetime.combine(max(from_opened, to_opened), time())  # both accounts must already exist
    cur.execute("INSERT INTO transfers (from_account_id, to_account_id, amount, status, created_at) VALUES (%s, %s, %s, %s, %s);",  # one transfer
    (from_id, to_id,  # sender and receiver
     fake.random_int(min=100, max=20000),  # amount
     fake.random_element(["success"] * 8 + ["failed", "pending"]),  # mostly successful
     fake.date_time_between(start_date=start, end_date=end)))  # when it happened

# crating refunds
cur.execute("SELECT transaction_id, amount, created_at FROM transactions WHERE status = 'success' ORDER BY transaction_id;")  # only successful payments can be refunded
paid = cur.fetchall()  # list of (id, amount, time)
for transaction_id, amount, created_at in fake.random_elements(paid, length=150, unique=True):  # pick 150 different payments
    status = fake.random_element(["completed", "completed", "completed", "processing", "rejected"])  # refund state
    requested_at = created_at + timedelta(days=fake.random_int(min=0, max=10))  # asked 0 to 10 days after paying
    completed_at = None  # empty (NULL) unless the refund finished
    if status == "completed":  # only finished refunds have a finish time
        completed_at = requested_at + timedelta(days=fake.random_int(min=1, max=7))  # finished 1 to 7 days later
    cur.execute("INSERT INTO refunds (transaction_id, amount, status, requested_at, completed_at) VALUES (%s, %s, %s, %s, %s);",  # one refund
    (transaction_id, amount, status, requested_at, completed_at))  # full refund of the payment amount

conn.commit()  # save everything together: all or nothing

for table in ["customers", "accounts", "merchants", "transactions", "transfers", "refunds"]:  # go through the six tables
    cur.execute(f"SELECT count(*) FROM {table};")  # safe here: the names are typed by us, not by a user
    print(table, cur.fetchone()[0])  # table name and its row count
conn.close()  # hang up
