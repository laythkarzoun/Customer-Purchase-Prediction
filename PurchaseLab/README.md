# Customer Purchase Prediction System

CMP307 · Laith Karzoun

A local Python experiment using PostgreSQL and logistic regression. All 1,000 customer records are fictional. No CSV, API key or download of customer data is needed.

![Architecture](architecture.png)

## Windows setup

Run in PowerShell from the extracted directory containing app.py. Install Python 3.12 and Docker Desktop first. Start Docker Desktop for PostgreSQL. The SQLite option needs only Python and the packages.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d db
docker compose exec db pg_isready -U postgres -d purchase
```

Wait until the last command reports accepting connections. Then run these commands.

```powershell
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe app.py --inspect
docker compose stop
```

For macOS/Linux use python3.12 and .venv/bin/python instead of the Windows launchers. On a local PostgreSQL 16 installation create a dedicated database named purchase and set DATABASE_URL to its connection URI if the defaults in compose.yaml differ. Skip Docker commands in this case. Keep local demo credentials off public networks. If port 5432 is occupied change the host port in compose.yaml and the corresponding port in DATABASE_URL.

## SQLite alternative

After package installation skip Docker and run the following.

```powershell
.\.venv\Scripts\python.exe app.py --offline
.\.venv\Scripts\python.exe app.py --offline --inspect
```

## Verification

A training run replaces the contents of lab_predictions and lab_customers in a transaction. Use only a dedicated demo database. Inspection reads the stored results without retraining. Expect 200 predictions and 147 matches on the supplied environment. See example-output.txt for the actual PostgreSQL run. Query timing varies. For an independent check run this SQL against the same database.

```sql
SELECT COUNT(*) AS saved,
       SUM(CASE WHEN purchased = predicted THEN 1 ELSE 0 END) AS correct
FROM lab_customers c JOIN lab_predictions p ON c.id = p.customer_id;
```

The Python client uses psycopg over TCP on localhost. schema.sql defines the tables. app.py handles generation, training and verification. architecture.dot is editable in Graphviz. The tested server was native PostgreSQL 16.2. The Compose configuration offers an alternative setup.
