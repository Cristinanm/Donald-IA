import os
import pymssql
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

def obtener_conexion():
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")

    return pymssql.connect(
        server=server,
        user=user,
        password=password,
        database=database,
        timeout=10
    )

def ejecutar_select(sql: str):
    conexion = obtener_conexion()
    df = pd.read_sql(sql, conexion)
    conexion.close()

    return df.fillna("").to_dict(orient="records")