import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()


def obtener_conexion():
    return pyodbc.connect(
        f"""
        DRIVER={{{os.getenv("DB_DRIVER")}}};
        SERVER={os.getenv("DB_SERVER")};
        DATABASE={os.getenv("DB_NAME")};
        UID={os.getenv("DB_USER")};
        PWD={os.getenv("DB_PASSWORD")};
        TrustServerCertificate=yes;
        """
    )


def obtener_esquema():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    contexto = "Base de datos: DonaldV2\n\n"
    contexto += "TABLAS:\n"

    cursor.execute("""
        SELECT 
            t.name AS Tabla,
            c.name AS Columna
        FROM sys.tables t
        INNER JOIN sys.columns c 
            ON t.object_id = c.object_id
        WHERE t.name <> 'sysdiagrams'
        ORDER BY t.name, c.column_id;
    """)

    tablas = {}

    for tabla, columna in cursor.fetchall():
        if tabla not in tablas:
            tablas[tabla] = []
        tablas[tabla].append(columna)

    for tabla, columnas in tablas.items():
        columnas_texto = ", ".join(columnas)
        contexto += f"{tabla}({columnas_texto})\n"

    contexto += "\nRELACIONES:\n"

    cursor.execute("""
        SELECT
            tp.name AS TablaOrigen,
            cp.name AS ColumnaOrigen,
            tr.name AS TablaDestino,
            cr.name AS ColumnaDestino
        FROM sys.foreign_keys fk
        INNER JOIN sys.foreign_key_columns fkc 
            ON fk.object_id = fkc.constraint_object_id
        INNER JOIN sys.tables tp 
            ON fkc.parent_object_id = tp.object_id
        INNER JOIN sys.columns cp 
            ON fkc.parent_object_id = cp.object_id
            AND fkc.parent_column_id = cp.column_id
        INNER JOIN sys.tables tr 
            ON fkc.referenced_object_id = tr.object_id
        INNER JOIN sys.columns cr 
            ON fkc.referenced_object_id = cr.object_id
            AND fkc.referenced_column_id = cr.column_id
        ORDER BY tp.name;
    """)

    for tabla_origen, columna_origen, tabla_destino, columna_destino in cursor.fetchall():
        contexto += f"{tabla_origen}.{columna_origen} = {tabla_destino}.{columna_destino}\n"

    conexion.close()

    return contexto