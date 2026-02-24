import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

url = URL.create(
    drivername="postgresql+psycopg2",
    username="postgres",
    password="1234",
    host="localhost",
    port=5432,
    database="fire_db"
)

engine = create_engine(url)

df = pd.read_csv("tickets.csv", encoding="utf-8")

df.columns = [
    "client_guid",
    "gender",
    "birth_date",
    "description",
    "attachment",
    "segment",
    "country",
    "region",
    "city",
    "street",
    "house"
]

df.to_sql("tickets", engine, if_exists="append", index=False)

print("✅ Tickets импортированы")